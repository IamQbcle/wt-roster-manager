"""Reviewed Spectre 35 data applied after raw API and older per-vehicle rules."""
from br_variants import read, write

SUBS = {
    'germ_sub_type_7': 'U-27', 'germ_sub_type_7b': 'U-45',
    'germ_sub_type_7c_41': 'U-292', 'germ_sub_type_9c_40': 'U-167',
    'us_sub_cachalot': 'USS Cachalot', 'us_sub_porpoise': 'USS Porpoise',
    'us_sub_dolphin': 'USS Dolphin', 'us_sub_plunger': 'USS Plunger',
}
# Absent from both the published lineup and the playable shop tree.
INTERNAL = {'us_sub_tang', 'germ_sub_type_21', 'spad_13_event',
            'ussr_aero_nkl_26', 'ussr_aero_nkl_26_42', 'sw_aero_mr_vp'}
WINTER = {
    'us_himag': ('VII', 'HIMAG', 'HIMAG'),
    'uk_battleship_king_georg_v': ('VI', 'HMS King George V', 'HMS King George V'),
    'su_22m4_iriaf': ('VII', 'Су-22М4 (Иран)', 'Su-22M4 (Iran)'),
    'r_38_belgium': ('II', 'R-38 (Бельгия)', 'R-38 (Belgium)'),
}
MARKET = {'f_16xl', 'ussr_battleship_oktyabrskaya_revolutsiya',
          'uk_fv107_scimitar_mk2', 'jp_destroyer_suzutsuki',
          'it_fiat_6616_ub', 'iar_81c_db_605', 'sw_patria_bmp_3'}
GOLD = {'jh_7a_prototype', 'ah_64d_lightweight_japan', 'uk_vickers_gbt_155'}
NAMES = {**SUBS, 'jp_mmpm': 'MMPM', 'iar_81c_db_605': 'IAR-81C (DB 605)'}
LOCALIZED = {
    'mig_29m2_egypt': ('МиГ-29М2 (Египет)', 'MiG-29M2 (Egypt)'),
    'mig_29k_india': ('МиГ-29К (Индия)', 'MiG-29K (India)'),
    'mirage_2000_9ead_uae': ('Mirage 2000-9EAD (ОАЭ)', 'Mirage 2000-9EAD (UAE)'),
    'f_16bm_indonesia': ('F-16BM (Индонезия)', 'F-16BM (Indonesia)'),
    'f_35a_finland': ('F-35A (Финляндия)', 'F-35A (Finland)'),
    'f_35a_netherlands': ('F-35A (Нидерланды)', 'F-35A (Netherlands)'),
    'f_35a_raaf': ('F-35A (Австралия)', 'F-35A (Australia)'),
    **{key: (name, name) for key, name in NAMES.items()},
    **{key: (ru, en) for key, (_, ru, en) in WINTER.items()},
}


def apply_boat_roles(vehicle, source):
    kind = source.get('vehicle_type')
    if kind not in ('boat', 'heavy_boat'):
        return
    subtypes = source.get('vehicle_sub_types') or []
    vehicle['class'] = 'coastal'
    vehicle['className'] = 'Малый флот'
    if kind == 'heavy_boat':
        vehicle.update(role='Тяжёлый катер', roleEn='Heavy boat')
    else:
        vehicle.update(role='Катер', roleEn='Boat')
    vehicle['boatRoles'] = [tag for tag in subtypes if tag in ('submarine_chaser', 'gun_boat')]
    aliases = [vehicle['role'], vehicle['roleEn']]
    if kind == 'heavy_boat':
        aliases.append('тяжелый катер')
    if 'submarine_chaser' in subtypes:
        aliases.extend(('морской охотник', 'sub-chaser', 'submarine chaser'))
    if 'gun_boat' in subtypes:
        aliases.extend(('канонерка', 'gunboat'))
    search = vehicle.get('search', '')
    for alias in aliases:
        if alias.casefold() not in search.casefold():
            search += ' ' + alias
    vehicle['search'] = search.strip()


def apply_vehicles(data, rows):
    raw = {row['identifier']: row for row in rows if row.get('identifier')}
    vehicles = read(data / 'vehicles.json')
    overrides = read(data / 'availability_overrides.json')
    changes = read(data / 'spectre_ratings.json')
    result = []
    for v in vehicles:
        key = v['id']
        source = raw.get(key, {})
        if key in INTERNAL and not source.get('release_date'):
            continue
        if key in {'us_sub_tang', 'germ_sub_type_21'} and source.get('release_date') in {'2026-11-17','2026-11-27'}:
            continue
        apply_boat_roles(v, source)
        if key in SUBS or source.get('vehicle_type') == 'submarine':
            v.update(role='Подлодка', roleEn='Submarine', className='Большой флот')
            v['class'] = 'bluewater'
            v['search'] = v.get('search', '').replace('Прочее', 'Подлодка')
            if key in SUBS:
                era = int(source.get('era') or 0)
                if 1 <= era <= 9:
                    v['rank'] = v['treeRank'] = ('', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX')[era]
                pack = key in {'germ_sub_type_7b', 'us_sub_plunger'}
                v.update(treePlacement='right' if pack else 'left',
                         status='Пакетная' if pack else 'Обычная', availability='available')
                v.pop('availability_reason', None)
            v['br'] = {mode: v['br'][mode] for mode in ('ab', 'rb')}
        if key in LOCALIZED:
            ru, en = LOCALIZED[key]
            v.update(name=ru, nameRu=ru, nameEn=en)
            v['search'] = ' '.join(dict.fromkeys((v.get('search','')+' '+ru+' '+en+' '+v['role']+' '+v['roleEn']).split()))
        if key in WINTER:
            v['treeRank'] = v['rank'] = WINTER[key][0]
        if key in WINTER or key in MARKET or key in GOLD or key == 'cn_t_34_85_tpo_50':
            status, ru, en = 'Акционная', 'Новогодний марафон', 'New Year’s Action Movie'
            if key in GOLD:
                status, ru, en = 'Премиум', 'За Золотые орлы', 'Golden Eagles'
            elif key in MARKET or key == 'cn_t_34_85_tpo_50' or source.get('on_marketplace'):
                status = 'Маркет'
                ru, en = 'Биржа при наличии купонов', 'Market when coupons are listed'
                v['market_available'] = True
            v.update(status=status, availability='available', availability_reason=en,
                     treePlacement='right', treePlacementSource='reviewed-2.63')
            overrides['items'][key] = dict(availability='available', ru=ru, en=en)
        for mode, (old, new) in changes.get(key, {}).items():
            # Stop applying a correction once upstream publishes another rating.
            if v['br'].get(mode) in old:
                v['br'][mode] = new
        result.append(v)
    write(data / 'vehicles.json', result)
    write(data / 'availability_overrides.json', overrides)
    for filename in ('display_names', 'display_names_ru', 'display_names_en'):
        path = data / (filename + '.json')
        names = read(path)
        names.update({k: pair[int(filename.endswith('_en'))] for k, pair in LOCALIZED.items()})
        write(path, names)
    submarines = sum(v.get('roleEn') == 'Submarine' for v in result)
    print(f'Roster: {len(result)} vehicles including {submarines} submarines.')


def apply_layout(data, order):
    layout = read(data / 'tech_tree_layout.json')
    vehicles = {v['id']: v for v in read(data / 'vehicles.json')}
    status = read(data / 'tech_tree_layout_status.json')
    counts = read(data / 'tech_tree_order_status.json')
    for key, tree in layout['items'].items():
        ranks = tree['ranks']
        sequence = []
        for rank, block in ranks.items():
            for side in (sum(block['leftCols'], []), block['right']):
                for node in sorted(side, key=lambda a: (a['row'], a['col'])):
                    sequence.extend(node.get('ids') or [node['id']])
        for vid, (rank, ru, en) in WINTER.items():
            v = vehicles.get(vid)
            if not v or vid in sequence or key != v['nation']+'|'+v['class'] or rank not in ranks:
                continue
            right = ranks[rank]['right']
            position = max((2*n['row']+n['col'] for n in right), default=-1)+1
            right.append(dict(type='unit', id=vid, label=ru, icon=v['local_image'],
                              row=position//2, col=position%2, req='', source='winter-2027'))
            sequence.append(vid)
        if key.endswith(('|bluewater','|coastal')) and sequence:
            order[key] = list(dict.fromkeys(sequence))
            counts['items'].setdefault(key, {}).update(
                count=len(order[key]), reason='Order from validated Wiki table and reviewed event slots')

        status[key]['placedUnits'] = len(set(sequence))
    write(data / 'tech_tree_order_status.json', counts)
    write(data / 'tech_tree_layout.json', layout)
    write(data / 'tech_tree_layout_status.json', status)
    for name in ('tech_tree_links', 'research_links'):
        path = data / (name+'.json')
        if path.exists():
            links = read(path)
            links['links'].setdefault('germ_sub_type_7', ['germ_sub_type_7c_41'])
            write(path, links)
