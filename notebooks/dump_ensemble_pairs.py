"""Dump held-out (x, LP activity, surrogate activity per checkpoint, country) for the 4 ensemble checkpoints."""
import sys, numpy as np
from pathlib import Path
sys.path.insert(0, '.'); sys.path.insert(0, 'scripts')
from sklearn.model_selection import train_test_split
from proto_iam_acceleration.lp_surrogate.sampling.ensemble import generate_ensemble_dual_dataset
from proto_iam_acceleration.lp_surrogate.scenarios.country import available_countries, SMALL_COUNTRY_PERCENTILE
from proto_iam_acceleration.lp_surrogate.scenarios.vocabulary import GLOBAL_TECHS
import importlib.util
spec = importlib.util.spec_from_file_location('eef', 'scripts/eval_ensemble_full.py'); 
import glob,os
iso3s = sorted(os.path.basename(f).split('_')[0] for f in glob.glob('data/ensemble/*_dual_stratified_ntpt100_seed0_geff.npz'))
print(len(iso3s),'countries from cache')
X, Y_act, Y_dual, cidx, _, fails = generate_ensemble_dual_dataset(iso3s=iso3s, n_per_tech=100, seed=0)
iso = np.array(iso3s)[cidx]
_, te = train_test_split(np.arange(len(X)), test_size=0.1, stratify=iso, random_state=0)
out = dict(x=X[te], y_lp=Y_act[te], iso3=iso[te], techs=np.array(GLOBAL_TECHS))
src = open('scripts/eval_ensemble_full.py').read()
ns = {}
exec(src[src.index('def _load_predict_fn'):src.index('def _country_metrics')], ns)
for arch, suf in [('bisect','bisect_price'),('bisect','bisect_price_rent'),('sigmoid','sigmoid_price'),('sigmoid','sigmoid_price_rent')]:
    out[suf] = ns['_load_predict_fn'](arch, f'models/ensemble/{suf}.pt')(X[te])
    print(suf, out[suf].shape)
np.savez_compressed('pairs.npz', **out); print(X[te].shape, len(fails), 'skipped')
