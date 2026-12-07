# Imports
import os
import warnings
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.neighbors import BallTree
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import r2_score, mean_absolute_error
warnings.filterwarnings("ignore")
pd.set_option("io.parquet.engine", "pyarrow")


# Path variables
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW  = os.path.join(BASE, "data", "raw")
PROC = os.path.join(BASE, "data", "processed")
OUT  = os.path.join(BASE, "results")
FIG  = os.path.join(BASE, "figures")
MOSAIKS_DIR = os.path.join(RAW, "mosaiks")
GDL_DIR     = os.path.join(RAW, "gdl_indicators")
SHP_DIR     = os.path.join(RAW, "shapefiles")

for d in (PROC, OUT, FIG):
    os.makedirs(d, exist_ok=True)


# Constants
OUTCOMES = ["iwi", "iwipov70", "stunting", "u5mort", "dtp3age1", "gap_eye", "shdi"]

OUTCOME_LABELS = {
    "iwi":       "IWI (Wealth)",
    "iwipov70":  "Poverty rate",
    "stunting":  "Stunting",
    "u5mort":    "U5 mortality",
    "dtp3age1":  "DTP3 coverage",
    "gap_eye":   "Gender schooling gap",
    "shdi":      "SHDI",
}

AFRICA_REGION = {
    # West Africa
    "BEN":"West","BFA":"West","CIV":"West","CPV":"West","GHA":"West","GIN":"West",
    "GMB":"West","GNB":"West","LBR":"West","MLI":"West","NER":"West","NGA":"West",
    "SEN":"West","SLE":"West","TGO":"West",
    # East Africa
    "COM":"East","DJI":"East","ERI":"East","ETH":"East","KEN":"East","MDG":"East",
    "MUS":"East","RWA":"East","SDN":"East","SOM":"East","SSD":"East","SYC":"East",
    "TZA":"East","UGA":"East",
    # Central Africa
    "BDI":"Central","CAF":"Central","CMR":"Central","COD":"Central","COG":"Central",
    "GAB":"Central","GNQ":"Central","STP":"Central","TCD":"Central",
    # Southern Africa
    "AGO":"Southern","BWA":"Southern","LSO":"Southern","MOZ":"Southern","MWI":"Southern",
    "NAM":"Southern","SWZ":"Southern","ZAF":"Southern","ZMB":"Southern","ZWE":"Southern",
    # North Africa
    "DZA":"North","EGY":"North","ESH":"North","LBY":"North","MAR":"North","MRT":"North",
    "TUN":"North",
}

NOT_SUB_SAHARAN = {"DZA", "EGY", "ESH", "LBY", "MAR", "TUN", "DJI"}
SUB_SAHARAN = set(AFRICA_REGION) - NOT_SUB_SAHARAN

WORSE_IS_HIGHER = {"iwi": False, "iwipov70": True, "stunting": True, "u5mort": True,
                   "dtp3age1": False, "gap_eye": False, "shdi": False}

ALPHAS = np.logspace(-4, 5, 19)

MIN_REGIONS = 5

NEIGHBOR_KS = (1, 3, 5, 10, 20, 40, 80)


# Helper functions
def load_gdl(filename, cols):
    path = os.path.join(GDL_DIR, filename)
    df = pd.read_csv(path)
    df.columns = df.columns.str.lower()
    keep = ["isocode3","country","continent","datasource","year","gdlcode","level","region"] + cols
    keep = [c for c in keep if c in df.columns]
    df = df[keep]
    df = df[(df["level"] == "Subnat") & (df["continent"] == "Africa")]
    return df


def pick_closest_year(df, value_cols, target_year=2019, max_gap=5):
    df = df.dropna(subset=value_cols, how="all").copy()
    df["year_gap"] = (df["year"] - target_year).abs()
    df["year_off"] = df["year"] - target_year
    df = df.sort_values(["gdlcode", "year_gap", "year_off"])
    df = df.drop_duplicates(subset="gdlcode", keep="first")
    df = df[df["year_gap"] <= max_gap]
    for col in value_cols:
        if col in df.columns:
            df[f"{col}_year"] = df["year"].where(df[col].notna(), pd.NA)
            if "datasource" in df.columns:
                df[f"{col}_source"] = df["datasource"].where(df[col].notna(), pd.NA)
    return df.drop(columns=["year_gap", "year_off"])


def add_previous_survey(labels, raw, col, key=None, min_gap=3):
    key = key or col
    track_source = "datasource" in raw.columns and raw["datasource"].notna().any()
    keep = ["gdlcode", "year", col] + (["datasource"] if track_source else [])
    obs = raw.dropna(subset=[col])[keep]
    m = labels[["gdlcode", f"{key}_year"]].dropna().merge(obs, on="gdlcode")
    m = (m[m["year"] <= m[f"{key}_year"] - min_gap]
         .sort_values("year").drop_duplicates("gdlcode", keep="last"))
    m = m[keep].rename(columns={col: f"{key}_prev", "year": f"{key}_prev_year", "datasource": f"{key}_prev_source"})
    return labels.merge(m, on="gdlcode", how="left")


def ridge_predict_path(X_tr, y_tr, X_te, alphas):
    x_mean, y_mean = X_tr.mean(axis=0), y_tr.mean()
    Xc = X_tr - x_mean
    evals, V = np.linalg.eigh(Xc @ Xc.T)
    Vty = V.T @ (y_tr - y_mean)
    KV = ((X_te - x_mean) @ Xc.T) @ V
    return np.stack([KV @ (Vty / (evals + a)) for a in alphas]) + y_mean


def fit_ridge_cv(X_tr, y_tr, groups, X_te, alphas=ALPHAS, cv=None, return_scores=False):
    alphas = np.asarray(alphas)
    if cv is None:
        cv = GroupKFold(n_splits=min(5, len(np.unique(groups))))
    scores, n_folds = np.zeros(len(alphas)), 0
    for tr, va in cv.split(X_tr, y_tr, groups):
        if len(np.unique(y_tr[va])) < 2:
            continue
        preds = ridge_predict_path(X_tr[tr], y_tr[tr], X_tr[va], alphas)
        scores += [r2_score(y_tr[va], p) for p in preds]
        n_folds += 1
    best_alpha = alphas[int(np.argmax(scores))] if n_folds else alphas[0]
    pred = ridge_predict_path(X_tr, y_tr, X_te, [best_alpha])[0]
    if return_scores:
        return pred, best_alpha, scores / max(n_folds, 1)
    return pred, best_alpha


def nearest_regions_predict(latlon_tr, y_tr, latlon_te, k):
    tree = BallTree(np.radians(latlon_tr), metric="haversine")
    _, idx = tree.query(np.radians(latlon_te), k=min(k, len(latlon_tr)))
    return y_tr[idx].mean(axis=1)


def fit_nearest_cv(latlon_tr, y_tr, groups, latlon_te, ks=NEIGHBOR_KS):
    cv = GroupKFold(n_splits=min(5, len(np.unique(groups))))
    scores = np.zeros(len(ks))
    for tr, va in cv.split(latlon_tr, y_tr, groups):
        if len(np.unique(y_tr[va])) < 2:
            continue
        scores += [r2_score(y_tr[va], nearest_regions_predict(latlon_tr[tr], y_tr[tr], latlon_tr[va], k)) for k in ks]
    best_k = ks[int(np.argmax(scores))]
    return nearest_regions_predict(latlon_tr, y_tr, latlon_te, best_k), best_k


def pooled_metrics(y_true, y_pred, groups):
    d = pd.DataFrame({"y": np.asarray(y_true, float), "p": np.asarray(y_pred, float), "g": np.asarray(groups)})
    y_mean_c = d.groupby("g")["y"].transform("mean")
    p_mean_c = d.groupby("g")["p"].transform("mean")
    yd, pd_ = d["y"] - y_mean_c, d["p"] - p_mean_c
    ss_between = ((y_mean_c - d["y"].mean()) ** 2).sum()
    ss_total = ((d["y"] - d["y"].mean()) ** 2).sum()
    return {"pooled_r2": r2_score(d["y"], d["p"]),
            "between_share": ss_between / ss_total,
            "between_r2": 1 - ((y_mean_c - p_mean_c) ** 2).sum() / ss_between,
            "within_r2": r2_score(yd, pd_),
            "within_r": np.corrcoef(yd, pd_)[0, 1]}


def compute_metrics(y_true, y_pred):
    if len(y_true) < 2:
        return np.nan, np.nan, np.nan
    r2  = r2_score(y_true, y_pred) if len(np.unique(y_true)) > 1 else np.nan
    mae = mean_absolute_error(y_true, y_pred)
    rho = stats.spearmanr(y_true, y_pred).correlation if len(y_true) > 2 else np.nan
    return r2, mae, rho