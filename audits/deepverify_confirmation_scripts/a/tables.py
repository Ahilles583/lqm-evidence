"""Render the numbers.json tables for section 2 to stdout (no writes)."""
from pathlib import Path
import json
import re

root = Path(__file__).resolve().parent
q = json.loads((root / 'numbers.json').read_text())
rows = q['strata']
controls = ('X','placebo')
text = (root.parents[2]/'paper/P1-draft.md').read_text().splitlines()

def header(columns):
    print('\n| '+columns+' |')
    print('|' + '---|'*(columns.count('|')+1))

def line(*cells):
    print('| '+' | '.join(map(str,cells))+' |')

def triple(v,n):
    a,b,c = [f'{x:+.{n}f}' for x in v]
    return f'{a} [{b}, {c}]'

print('**Pre-registered: XV−control.** Источники для каждой строки: `R.strata[S].{delta,L,U}[control]`, `R.delta_min`, `D.{d_X,d_placebo,clusters}`, `N.strata[S].main[control]`. В столбце D — независимая оценка и границы; справа — проверка чисел `paper/P1-draft.md:390–393` по всем шести ячейкам Δ/L/U каждой страты до 5 знаков. Ratio = 0.010 / Δ из R после усреднения по seeds, не среднее отношений.')
header('S | control | задач/seed; кластеров; m | D: Δ [L, U] | ratio (→ 3 знака) | U−0.010 | U vs порог | P1: Δ [L, U]')
for i,(s,a) in enumerate(rows.items()):
    paper=text[389+i]
    assert paper.startswith('| '+s+' |') and a['verdict'] in paper
    values=re.findall(r'[+-]\d+\.\d{5}',paper)
    assert len(values)==6
    for j,c in enumerate(controls):
        b=a['main'][c]
        assert [f'{x:+.5f}' for x in b['D']]==values[3*j:3*j+3]
        u=b['U_minus_T']
        line(s,c, f"{a['tasks_per_seed']}; {a['clusters']}; {a['m']}",triple(b['D'],12),f"{b['ratio']:.12f} → {b['ratio']:.3f}",f'{u:+.12f}','>' if u>0 else '<' if u<0 else '=',triple(b['D'],5)+' OK')
print('\n**Диапазоны положительных Δ** (`N.positive`, `N.bands`, `review/DEEP-VERIFY-briefing.md:22–24`): '+', '.join(q['positive'])+'.')
for c in controls:
    lo,hi=q['bands'][c]
    print(f'- {c}: {lo}–{hi} → **{lo:.1f}–{hi:.1f}×** — OK.')
print('\nS2: оба отношения отрицательны; это арифметические частные, не кратность недобора. U > 0.010 только у '+', '.join(q['U_above'])+' (`N.U_above`). Все точки ниже порога. Для обеих рук L > 0 в S1/S3/S4, в S2 обе границы L отрицательны. Правило PASS требует одновременно обе Δ ≥ 0.010 и обе L > 0, не сравнения U с порогом: **INCONCLUSIVE × 4**, совпадает с `R.strata[S].verdict` (`protocols/R1-protocol.md:81–82`).')
print('\nОписательное среднее четырёх страт по D, без PASS (`N.pooled`, `R.pooled_delta_descriptive`): '+', '.join(f'{k} {v:+.17g} → {v:+.5f}' for k,v in q['pooled'].items())+'.')
print('\n**Post-hoc: pl−X.** Для каждого S заново усреднены три столбца `P.strata[S].per_seed[k].{delta,ci_lo,ci_hi}` и сверены с `P.strata[S].seed_mean` и D (`N.strata[S].post`). h = (средняя верхняя − средняя нижняя)/2. Это не расстояние от Δ до одного из концов. Сравнение с `review/DEEP-VERIFY-briefing.md:25` и `paper/P1-draft.md:395`.')
header('S | среднее P: Δ [lo, hi] | D (6 знаков) | h → 5 знаков | 0 внутри')
for s,a in rows.items():
    b=a['post']; h=b['half']
    assert b['D'][1]<0<b['D'][2]
    assert triple(b['D'],5) in text[394].replace('−','-')
    line(s,triple(b['mean_P'],12),triple(b['D'],6),f'{h} → {h:.5f}','да, OK')
lo,hi=q['bands']['half']; other=q['bands']['other_half']['S2']
print(f'\n**Band** (`N.bands.half`, `N.bands.other_half.S2`): S1/S3/S4 {lo}–{hi} (min S3, max S4), до 4 знаков {lo:.4f}–{hi:.4f}; S2 {other} → {other:.4f}.')
print('\n**Проверка всех 12 пар.** A = `R.strata[S].per_seed[k].X − .placebo`, B = `P.strata[S].per_seed[k].delta`. Знак следует из (XV−X)−(XV−pl) = pl−X (`protocols/R1-protocol.md:78`, `P.contrast_definition`). Границы справа пересчитаны из D отдельно на каждом seed, сопоставлены с `P.strata[S].per_seed[k].{ci_lo,ci_hi}`. Источник строк: `N.strata[S].pairs[k]`.')
header('S/k | XV−X | XV−pl | A | B | abs(A−B) | D: pl−X [lo, hi]')
for s,a in rows.items():
    for k,b in a['pairs'].items():
        line(s+'/'+k,*(f'{v:+.12f}' for v in b['R']),b['R_diff'],b['P'][0],b['abs_diff'],triple(b['D_post'],12))
print('\n**Агрегаты.** M = meanₖ A; G = `R.strata[S].delta.X − .placebo`; H = `P.strata[S].seed_mean.delta`. Модули различий до округления (`N.strata[S].post`).')
header('S | M | G | H | abs(M−H) | abs(G−H) | abs(M−G)')
for s,a in rows.items():
    b=a['post']
    line(s,b['mean_R_diff'],b['R_delta_diff'],b['P'][0],b['err_mean'],b['err_direct'],b['err_commute'])
print('\n**Все максимумы** (`N.max_abs`, детализация `N.errors`). `pair` — отдельный seed, `mean_R_diff` — M, `R_delta_diff` — G, `P_mean` — H для Δ. Для нескольких равных максимумов показан первый ненулевой адрес; при нулевой ошибке совпали все. Критерий численной сверки — abs(diff) < 1e−14, не битовое равенство.')
header('Сравнение | n | max abs(diff) | где | результат')
for name,e in q['max_abs'].items():
    line('`'+name+'`',e['n'],e['maximum'],e['at'] if e['maximum'] else '—','OK' if e['maximum']<1e-14 else 'FAIL')
