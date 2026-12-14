# -*- coding: utf-8 -*-
"""Generate HUD v2: tabbed main window (队伍/速查/设置) + separate opponent window."""
import io, json, difflib, csv, re, os

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')

def load(name):
    return json.load(io.open(D + '\\' + name, encoding='utf-8'))

hnames = load('hnames.json'); hmap = load('hmap.json'); abil = load('abilities.json')
evy = load('species.json'); itemnames = load('items_hack.json'); drops = load('drops.json')
dex = load('site_data.json'); names_nat = {k: v['zh'] for k, v in evy.items()}
NAT2CODE = {int(k): v for k, v in load('nat2code.json').items()}
LEARNS = {int(k): v for k, v in load('learnsets.json').items()}
EVO = {int(k): v for k, v in load('evo.json').items()}
ABILDESC = load('abildesc.json')
PP = load('pp.json')
TMMOVES = {int(k): v for k, v in load('tmmoves.json').items()}

def _final_nat():
    rows = list(csv.DictReader(io.open(D + r'\pokemon_species.csv', encoding='utf-8')))
    parent = {}
    for r in rows:
        parent[int(r['id'])] = int(r['evolves_from_species_id']) if r['evolves_from_species_id'] else None
    kids = {}
    for k, v in parent.items():
        if v:
            kids.setdefault(v, []).append(k)
    out = {}
    for nat in list(parent.keys()):
        n = nat
        seen = set()
        while n in kids and kids[n] and n not in seen:
            seen.add(n)
            n = kids[n][0]
        out[nat] = n
    return out

FINAL_NAT = _final_nat()
CODE2NAT = {v: k for k, v in NAT2CODE.items()}
FINALC = {}
for code, nat in CODE2NAT.items():
    fc = NAT2CODE.get(FINAL_NAT.get(nat, nat))
    if fc:
        FINALC[code] = fc
dexidx = load('dexidx.json')

def dict_str(d):
    return '{' + ','.join('{%s,"%s"}' % (k, str(v).replace('"', '\\"')) for k, v in sorted(d.items(), key=lambda kv: int(kv[0]))) + '}'

def dict_arr(d):
    out = []
    for k, v in sorted(d.items(), key=lambda kv: int(kv[0])):
        out.append('{%s,new[]{"%s","%s"}}' % (k, v[0], v[1]))
    return '{' + ','.join(out) + '}'

def dict_int(d):
    return '{' + ','.join('{%s,%s}' % (k, v) for k, v in sorted(d.items(), key=lambda kv: int(kv[0]))) + '}'

# ev yield text per hack code (via national id)
STAT = {'hp': 'HP', 'attack': '物攻', 'defense': '物防', 'special-attack': '特攻', 'special-defense': '特防', 'speed': '速度'}
evyield = {}
for code, nat in hmap.items():
    s = evy.get(str(nat))
    if not s:
        continue
    eff = s.get('effort') or {}
    if eff:
        evyield[code] = '、'.join('%s+%d' % (STAT[k], v) for k, v in sorted(eff.items(), key=lambda kv: -kv[1]))

# growth rate per hack code (1 slow, 2 medium, 3 fast, 4 medium slow, 5 erratic, 6 fluctuating)
growth_id = {}
for r in csv.DictReader(io.open(D + r'\pokemon_species.csv', encoding='utf-8', newline='')):
    gid = (r.get('growth_rate_id') or '').strip()
    if gid.isdigit():
        growth_id[int(r['id'])] = int(gid)
growth = {}
for code, nat in hmap.items():
    g = growth_id.get(int(nat))
    if g:
        growth[code] = g

# final stats per hack code
chain = {int(r['id']): int(r['evolution_chain_id']) for r in csv.DictReader(io.open(D + r'\pokemon_species.csv', encoding='utf-8', newline=''))}
best = {}
for sid, s in evy.items():
    c = chain.get(int(sid))
    if c is None:
        continue
    if c not in best or s['bst'] > best[c]['bst']:
        best[c] = s
finalstats = {}
for code, nat in hmap.items():
    s = evy.get(str(nat))
    if not s:
        continue
    f = best.get(chain.get(int(nat)), s)
    b = f['base']
    finalstats[code] = '%d,%d,%d,%d,%d,%d,%d' % (f['bst'], b['attack'], b['special-attack'], b['speed'], b['defense'], b['special-defense'], b['hp'])

types = {}
TYPE_ZH = {'normal': '一般', 'fighting': '格斗', 'flying': '飞行', 'poison': '毒', 'ground': '地面',
           'rock': '岩石', 'bug': '虫', 'ghost': '幽灵', 'steel': '钢', 'fire': '火', 'water': '水',
           'grass': '草', 'electric': '电', 'psychic': '超能', 'ice': '冰', 'dragon': '龙', 'dark': '恶'}
for code, nat in hmap.items():
    s = evy.get(str(nat))
    if s:
        ts = [TYPE_ZH[t] for t in s['types'] if t in TYPE_ZH]
        if ts:
            types[code] = '/'.join(ts)

moves = load('moves.json')
moves_src = ';'.join('%s:%s,%d,%s,%s' % (k, v[0], v[1], v[2], v[3]) for k, v in sorted(moves.items(), key=lambda kv: int(kv[0])))

# chart
TYPES = ['一般', '格斗', '飞行', '毒', '地面', '岩石', '虫', '幽灵', '钢', '火', '水', '草', '电', '超能', '冰', '龙', '恶']
T = {n: i for i, n in enumerate(TYPES)}
CH = {}
def setr(a, d, v):
    CH.setdefault(T[a], {})[T[d]] = v
for a, dl in [
    ('一般', {'岩石': .5, '钢': .5, '幽灵': 0}), ('格斗', {'一般': 2, '岩石': 2, '钢': 2, '冰': 2, '恶': 2, '毒': .5, '飞行': .5, '超能': .5, '虫': .5, '幽灵': 0}),
    ('飞行', {'格斗': 2, '虫': 2, '草': 2, '岩石': .5, '钢': .5, '电': .5}), ('毒', {'草': 2, '毒': .5, '地面': .5, '岩石': .5, '幽灵': .5, '钢': 0}),
    ('地面', {'毒': 2, '岩石': 2, '钢': 2, '火': 2, '电': 2, '虫': .5, '草': .5, '飞行': 0}), ('岩石', {'飞行': 2, '虫': 2, '火': 2, '冰': 2, '格斗': .5, '地面': .5, '钢': .5}),
    ('虫', {'草': 2, '超能': 2, '恶': 2, '格斗': .5, '飞行': .5, '毒': .5, '幽灵': .5, '钢': .5, '火': .5}), ('幽灵', {'超能': 2, '幽灵': 2, '恶': .5, '钢': .5, '一般': 0}),
    ('钢', {'岩石': 2, '冰': 2, '钢': .5, '火': .5, '水': .5, '电': .5}), ('火', {'虫': 2, '草': 2, '冰': 2, '钢': 2, '岩石': .5, '火': .5, '水': .5, '龙': .5}),
    ('水', {'地面': 2, '岩石': 2, '火': 2, '水': .5, '草': .5, '龙': .5}), ('草', {'地面': 2, '岩石': 2, '水': 2, '飞行': .5, '毒': .5, '虫': .5, '钢': .5, '火': .5, '草': .5, '龙': .5}),
    ('电', {'飞行': 2, '水': 2, '地面': 0, '草': .5, '电': .5, '龙': .5}), ('超能', {'格斗': 2, '毒': 2, '钢': .5, '超能': .5, '恶': 0}),
    ('冰', {'飞行': 2, '地面': 2, '草': 2, '龙': 2, '钢': .5, '火': .5, '水': .5, '冰': .5}), ('龙', {'龙': 2, '钢': .5}),
    ('恶', {'幽灵': 2, '超能': 2, '格斗': .5, '恶': .5, '钢': .5})]:
    for dd, v in dl.items():
        setr(a, dd, v)
chart = ','.join(str(CH.get(a, {}).get(d, 1)) for a in range(17) for d in range(17))

# dex rows
CODE_BY_NAME = {}
for _code, _nm in hnames.items():
    CODE_BY_NAME.setdefault(_nm, int(_code))

def match_code(name, nat=None):
    # national id is authoritative: the hack renumbered species and names differ
    if nat is not None:
        c = NAT2CODE.get(int(nat))
        if c:
            return c
    if name in CODE_BY_NAME:
        return CODE_BY_NAME[name]
    return -1

rows = []
map_count = {}
for r in dex:
    locs = '、'.join('%s%s %d%%' % (l['loc'], ('·' + l['sub']) if l.get('sub') else '', l['pct']) for l in r['locs'][:4])
    names = []
    for l in r['locs']:
        nm = l['loc']
        if nm not in names:
            names.append(nm)
        map_count[nm] = map_count.get(nm, 0) + 1
    rows.append('\t'.join([('%.1f' % r['stars']), r['name'], '/'.join(r['types']), r['ev'], locs, r['dir'],
                            str(r['bst']), '|'.join(names), str(match_code(r['name'], r.get('id')))]))
dex_src = '\n'.join(rows).replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')

ORDER = ['101道路', '102道路', '103道路', '104道路', '橙华市', '橙华森林', '116道路', '卡绿隧道',
         '105水道', '武斗镇', '106水道', '石之洞窟', '107水道', '108水道', '109水道', '凯那市',
         '110道路', '117道路', '111道路', '112道路', '炎之秘道', '113道路', '碎石山路', '114道路',
         '115道路', '流星瀑布', '118道路', '119道路', '120道路', '121道路', '122水道', '123道路',
         '水静市', '124水道', '绿岭市', '125水道', '126水道', '127水道', '128水道', '129水道',
         '130水道', '131水道', '暮水镇', '132水道', '133水道', '134水道', '送神火山', '觉醒寺',
         '海底洞窟', '琉璃岛', '天空之柱', '冠军之路', '浅滩洞穴', '火岩团藏身处', '新紫堇',
         '废弃游轮', '幻影之塔', '野生原野区']
rank = {n: i for i, n in enumerate(ORDER)}
maps_src = ';'.join('%s:%d' % kv for kv in sorted(map_count.items(), key=lambda kv: (rank.get(kv[0], 999), kv[0])))

natures = [("勤奋", "", ""), ("怕寂寞", "物攻", "物防"), ("勇敢", "物攻", "速度"), ("固执", "物攻", "特攻"),
           ("调皮", "物攻", "特防"), ("大胆", "物防", "物攻"), ("坦率", "", ""), ("悠闲", "物防", "速度"),
           ("淘气", "物防", "特攻"), ("乐天", "物防", "特防"), ("胆小", "速度", "物攻"), ("急躁", "速度", "物防"),
           ("认真", "", ""), ("爽朗", "速度", "特攻"), ("天真", "速度", "特防"), ("内敛", "特攻", "物攻"),
           ("慢吞吞", "特攻", "物防"), ("冷静", "特攻", "速度"), ("害羞", "", ""), ("马虎", "特攻", "特防"),
           ("温和", "特防", "物攻"), ("温顺", "特防", "物防"), ("自大", "特防", "速度"), ("慎重", "特防", "特攻"),
           ("浮躁", "", "")]
nat_src = '{' + ','.join('new[]{"%s","%s","%s"}' % n for n in natures) + '}'
abilw = {'威吓': 1.0, '浮游': 1.0, '大力士': 1.0, '瑜伽之力': 1.0, '加速': 1.0, '神奇守护': 1.0, '变幻自如': 1.0,
         '舍身': 1.0, '技术高手': 1.0, '再生力': 1.0, '自然回复': 1.0, '恶作剧之心': 1.0, '魔法反射': 1.0,
         '毛皮大衣': 1.0, '多重鳞片': 1.0, '坚硬爪子': 0.8, '猛火': 0.6, '激流': 0.6, '茂盛': 0.6, '虫之预感': 0.6,
         '同步': 0.6, '复制': 0.6, '结实': 0.6, '坚硬': 0.6, '引火': 0.6, '蓄水': 0.6, '蓄电': 0.6, '避雷针': 0.6,
         '静电': 0.5, '孢子': 0.6, '精神力': 0.5, '锐利目光': 0.3, '脱皮': 0.4, '懒惰': -1.0, '慢启动': -1.0,
         '笨拙': -1.0, '无防守': -0.8, '逃足': -1.0, '蹒跚': -0.6, '心情不定': -0.4}
abilw_src = ';'.join('%s:%s' % kv for kv in abilw.items())

NAME_STARS = {}
for r in dex:
    NAME_STARS[r['name']] = r['stars']

PAYLOAD = dict(
    NAMES=dict_str(hnames), HMAP=dict_int(hmap), ABIL=dict_arr(abil), NAT=nat_src,
    EVY=(';'.join('%s:%s' % (k, v) for k, v in sorted(evyield.items(), key=lambda kv: int(kv[0])))),
    FINAL=(';'.join('%s:%s' % (k, v) for k, v in sorted(finalstats.items(), key=lambda kv: int(kv[0])))),
    ABILW=abilw_src,
    STARS=(';'.join('%s:%.1f' % (code, NAME_STARS[nm]) for code, nm in sorted(hnames.items(), key=lambda kv: int(kv[0])) if nm in NAME_STARS)),
    BS=(';'.join('%s:%d,%d,%d,%d,%d,%d' % (c, evy[str(n)]['base']['hp'], evy[str(n)]['base']['attack'], evy[str(n)]['base']['defense'], evy[str(n)]['base']['speed'], evy[str(n)]['base']['special-attack'], evy[str(n)]['base']['special-defense']) for c, n in sorted(hmap.items(), key=lambda kv: int(kv[0])) if str(n) in evy)), ITEM=(';'.join('%s:%s' % (k, v) for k, v in sorted(itemnames.items(), key=lambda kv: int(kv[0])))), DROPS=(';'.join('%s:%s' % (k, v) for k, v in sorted(drops.items(), key=lambda kv: int(kv[0])))),
    TYPES=(';'.join('%s:%s' % (k, v) for k, v in sorted(types.items(), key=lambda kv: int(kv[0])))),
    CHART=chart, MOVES=moves_src, DEX=dex_src, MAPS=maps_src, GROWTH=dict_int(growth),
    DEXIDX=(';'.join('%s:%s' % kv for kv in sorted(dexidx.items(), key=lambda kv: int(kv[0])))),
    FINALC=(';'.join('%s:%s' % kv for kv in sorted(FINALC.items()))),
    LEARN=(';'.join('%s:%s' % (c, ','.join('%d-%d' % (lv, mv) for lv, mv in ls))
                    for c, ls in sorted(LEARNS.items()))),
    BUILDS=io.open(D + r'\\builds_payload.txt', encoding='utf-8').read(),
    PP=(';'.join('%s:%s' % (k, v) for k, v in sorted(PP.items(), key=lambda kv: int(kv[0])))),
    ABILDESC=(';'.join('%s|%s' % (k, v.replace(';','，').replace('|','/')) for k, v in sorted(ABILDESC.items()))),
    EVO=(';'.join('%s:%s' % (c, ','.join('%d/%d/%d' % (m, prm, tgt) for m, prm, tgt in lst))
                  for c, lst in sorted(EVO.items()))),
    TMM=(';'.join('%s:%s' % (c, ','.join(str(m) for m in mv)) for c, mv in sorted(TMMOVES.items()))),
)
io.open(D + r'\payload_v2.json', 'w', encoding='utf-8').write(json.dumps(PAYLOAD, ensure_ascii=False))
print('payload ready: DEX rows=%d, names=%d, moves=%d' % (len(rows), len(hnames), len(moves)))
