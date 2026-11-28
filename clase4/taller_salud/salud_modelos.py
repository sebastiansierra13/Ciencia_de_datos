"""Limpieza determinista, pipelines y evaluación sin fuga entre pacientes."""
from pathlib import Path
import json
import unicodedata

import joblib
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             f1_score, mean_absolute_error, mean_squared_error,
                             precision_score, recall_score, r2_score, roc_auc_score)
from sklearn.model_selection import StratifiedGroupKFold, GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parent
MODELOS = ROOT / 'modelos'
SEED = 42
FEATURES = {
    'citas': ['dias_anticipacion', 'es_telemedicina', 'hora_cita', 'edad', 'estrato'],
    'riesgo': ['edad', 'imc', 'hipertension', 'diabetes', 'presion_sistolica', 'nivel_glucosa'],
    'costo': ['tarifa_base', 'duracion_min', 'anios_experiencia', 'estrato', 'es_telemedicina'],
}
LIMITES = {
    'edad': (0, 110), 'imc': (12, 60), 'tiempo_espera_min': (0, None),
    'dias_anticipacion': (0, None), 'hora_cita': (0, 23), 'estrato': (1, 6),
    'anios_experiencia': (0, None), 'duracion_min': (0.000001, None),
    'tarifa_base': (0.000001, None), 'presion_sistolica': (0.000001, None),
    'presion_diastolica': (0.000001, None), 'nivel_glucosa': (0.000001, None),
    'es_telemedicina': (0, 1), 'hipertension': (0, 1), 'diabetes': (0, 1),
}


def normalizar(valor):
    if pd.isna(valor):
        return None
    s = unicodedata.normalize('NFKD', str(valor).strip().casefold())
    return ''.join(c for c in s if not unicodedata.combining(c))


def limpiar_categorias(df):
    """Reglas fijas, sin aprender parámetros del conjunto de prueba."""
    out = df.copy()
    out['especialidad'] = out['especialidad'].astype('string').str.strip().str.title()
    out['genero'] = out['genero'].map(normalizar).map({'m': 'M', 'masculino': 'M', 'f': 'F', 'femenino': 'F'})
    out['estado_cita'] = out['estado_cita'].map(normalizar).map({
        'completada': 'Completada', 'cancelada': 'Cancelada', 'canselada': 'Cancelada'})
    out['nivel_riesgo'] = out['nivel_riesgo'].map(normalizar).map({'bajo': 'Bajo', 'medio': 'Medio', 'alto': 'Alto'})
    return out


def limpiar_outliers_y_fechas(df):
    """Conserva filas; convierte valores imposibles en NA para imputación dentro del pipeline."""
    out = df.copy()
    out['fecha_nacimiento'] = pd.to_datetime(out['fecha_nacimiento'], errors='coerce')
    out['fecha_hora'] = pd.to_datetime(out['fecha_hora'], errors='coerce')
    out['edad'] = (out['fecha_hora'] - out['fecha_nacimiento']).dt.total_seconds() / (365.2425 * 86400)
    out['hora_cita'] = out['fecha_hora'].dt.hour
    for name in [*LIMITES, 'costo_total']:
        if name in out:
            out[name] = pd.to_numeric(out[name], errors='coerce').astype(float)
    for name, (lo, hi) in LIMITES.items():
        if name not in out:
            continue
        invalid = (out[name] < lo) | ~np.isfinite(out[name])
        if hi is not None:
            invalid |= out[name] > hi
        if name in ['estrato', 'hora_cita', 'es_telemedicina', 'hipertension', 'diabetes']:
            invalid |= out[name].mod(1).ne(0)
        out.loc[invalid, name] = np.nan
    return out


class RecorteIQR(BaseEstimator, TransformerMixin):
    """Cotas amplias (3 IQR), calculadas solo al ajustar el pipeline de entrenamiento."""
    def fit(self, X, y=None):
        array = np.asarray(X, dtype=float)
        q1, q3 = np.nanpercentile(array, [25, 75], axis=0)
        iqr = q3 - q1
        self.lower_ = np.where(iqr > 0, q1 - 3 * iqr, -np.inf)
        self.upper_ = np.where(iqr > 0, q3 + 3 * iqr, np.inf)
        return self

    def transform(self, X):
        return np.clip(np.asarray(X, dtype=float), self.lower_, self.upper_)


def pipeline_modelo(nombre):
    features = FEATURES[nombre]
    categorical = [c for c in ['estrato'] if c in features]
    numeric = [c for c in features if c not in categorical]
    numeric_pipeline = Pipeline([
        ('imputar', SimpleImputer(strategy='median', keep_empty_features=True)),
        ('recortar', RecorteIQR()), ('escalar', StandardScaler()),
    ])
    transformers = [('numericas', numeric_pipeline, numeric)]
    if categorical:
        transformers.append(('categoricas', Pipeline([
            ('imputar', SimpleImputer(strategy='most_frequent', keep_empty_features=True)),
            ('codificar', OneHotEncoder(handle_unknown='ignore', sparse_output=False)),
        ]), categorical))
    estimator = {
        'citas': RandomForestClassifier(n_estimators=250, min_samples_leaf=5,
                                       class_weight='balanced', random_state=SEED, n_jobs=-1),
        'riesgo': GradientBoostingClassifier(n_estimators=100, max_depth=2,
                                             min_samples_leaf=5, random_state=SEED),
        'costo': Ridge(alpha=10),
    }[nombre]
    return Pipeline([('preprocesar', ColumnTransformer(transformers)), ('modelo', estimator)])


def entrenar(nombre, df):
    target = {'citas': 'estado_cita', 'riesgo': 'nivel_riesgo', 'costo': 'costo_total'}[nombre]
    if nombre == 'costo':
        valid = df[target].notna() & np.isfinite(df[target]) & (df[target] > 0)
    else:
        valid = df[target].isin(['Completada','Cancelada'] if nombre=='citas' else ['Bajo','Medio','Alto'])
    data = df.loc[valid].copy()
    X = data[FEATURES[nombre]]
    y = data[target]
    if nombre=='citas':
        y = (y == 'Cancelada').astype(int)
    groups = data['id_paciente']
    assert groups.notna().all()
    if nombre=='costo':
        train, test = next(GroupShuffleSplit(n_splits=1, test_size=.2, random_state=SEED).split(X,y,groups))
    else:
        # Aproximación estratificada 80/20, manteniendo todas las citas de un paciente juntas.
        train, test = next(StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED).split(X,y,groups))
        assert set(y.iloc[train])==set(y.iloc[test])==set(y)
    assert not set(groups.iloc[train]) & set(groups.iloc[test])
    model = pipeline_modelo(nombre)
    model.fit(X.iloc[train], y.iloc[train])
    prediction = model.predict(X.iloc[test])
    baseline = DummyRegressor(strategy='mean') if nombre=='costo' else DummyClassifier(strategy='most_frequent')
    baseline.fit(np.zeros((len(train),1)), y.iloc[train])
    baseline_prediction = baseline.predict(np.zeros((len(test),1)))
    result = {
        'objetivo': target, 'variables': FEATURES[nombre], 'algoritmo': type(model[-1]).__name__,
        'semilla': SEED, 'filas_fuente': len(df), 'filas_utilizadas': len(data),
        'excluidas_sin_objetivo_valido': int((~valid).sum()),
        'entrenamiento': len(train), 'prueba': len(test),
        'pacientes_entrenamiento': int(groups.iloc[train].nunique()),
        'pacientes_prueba': int(groups.iloc[test].nunique()), 'pacientes_compartidos': 0,
        'predictoras_totalmente_nulas_en_train': X.iloc[train].columns[X.iloc[train].isna().all()].tolist(),
    }
    if nombre=='costo':
        def regression_metrics(pred):
            return {'MAE': float(mean_absolute_error(y.iloc[test], pred)),
                    'RMSE': float(np.sqrt(mean_squared_error(y.iloc[test], pred))),
                    'R2': float(r2_score(y.iloc[test], pred))}
        result['metricas'] = regression_metrics(prediction)
        result['linea_base'] = regression_metrics(baseline_prediction)
        result['predicciones_negativas_test'] = int((prediction < 0).sum())
    else:
        labels = [0,1] if nombre=='citas' else ['Bajo','Medio','Alto']
        def classification_metrics(pred):
            metrics = {'accuracy': float(accuracy_score(y.iloc[test],pred)),
                       'F1_macro': float(f1_score(y.iloc[test],pred,average='macro',zero_division=0)),
                       'F1_ponderado': float(f1_score(y.iloc[test],pred,average='weighted',zero_division=0))}
            if nombre=='citas':
                metrics.update(precision=float(precision_score(y.iloc[test],pred,zero_division=0)),
                               recall=float(recall_score(y.iloc[test],pred,zero_division=0)),
                               F1=float(f1_score(y.iloc[test],pred,zero_division=0)))
            return metrics
        result['metricas'] = classification_metrics(prediction)
        result['linea_base'] = classification_metrics(baseline_prediction)
        result['clases'] = ['Completada','Cancelada'] if nombre=='citas' else labels
        result['matriz_confusion'] = confusion_matrix(y.iloc[test],prediction,labels=labels).tolist()
        result['reporte_por_clase'] = classification_report(y.iloc[test],prediction,labels=labels,
            target_names=result['clases'],zero_division=0,output_dict=True)
        result['balance_total'] = {str(k):int(v) for k,v in y.value_counts().items()}
        result['balance_train'] = {str(k):int(v) for k,v in y.iloc[train].value_counts().items()}
        result['balance_test'] = {str(k):int(v) for k,v in y.iloc[test].value_counts().items()}
        if nombre=='citas':
            result['metricas']['ROC_AUC'] = float(roc_auc_score(y.iloc[test],model.predict_proba(X.iloc[test])[:,1]))
            result['linea_base']['ROC_AUC'] = .5
    # Test predictions remain in memory for aggregated diagnostic figures, never exported row-by-row.
    return model, result, y.iloc[test].to_numpy(), np.asarray(prediction)


def guardar_modelos(modelos, resultados):
    MODELOS.mkdir(exist_ok=True)
    for nombre, model in modelos.items():
        joblib.dump(model, MODELOS/f'modelo_{nombre}.joblib')
    (MODELOS/'metricas.json').write_text(
        json.dumps(resultados,ensure_ascii=False,indent=2),encoding='utf-8')


def validar_entrada(nombre, values):
    if set(values)!=set(FEATURES[nombre]):
        raise ValueError('Los campos no coinciden con las variables obligatorias del modelo.')
    converted = {}
    for field in FEATURES[nombre]:
        try:
            value = float(values[field])
        except (ValueError,TypeError):
            raise ValueError(f'El campo {field} debe ser numérico.') from None
        lo, hi = LIMITES[field]
        if not np.isfinite(value) or value<lo or (hi is not None and value>hi):
            raise ValueError(f'Valor fuera del rango admitido en {field}.')
        if field in ['estrato','hora_cita','es_telemedicina','hipertension','diabetes'] and value%1!=0:
            raise ValueError(f'El campo {field} requiere un valor entero.')
        converted[field]=value
    return pd.DataFrame([converted],columns=FEATURES[nombre])


def predecir(nombre, modelo, values):
    X=validar_entrada(nombre,values)
    raw=modelo.predict(X)[0]
    if nombre=='costo':
        if raw<0:
            return {'fuera_de_dominio':True, 'mensaje':'El modelo produjo un costo negativo; no se ofrece como estimación válida.'}
        return {'costo':float(raw)}
    classes=list(modelo.classes_)
    probabilities=modelo.predict_proba(X)[0]
    if nombre=='citas':
        return {'clase':'Cancelada' if int(raw)==1 else 'Completada',
                'probabilidad_cancelacion':float(probabilities[classes.index(1)])}
    return {'clase':str(raw),'probabilidades':{str(c):float(p) for c,p in zip(classes,probabilities)}}
