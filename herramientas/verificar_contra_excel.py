"""Verificación independiente de la puntuación contra el Excel ORIGINAL de AuditScripts.

Llena la hoja original (AuditScripts CIS Controls Initial Assessment Tool v8.0a) con 9 escenarios de
respuestas, deja que LibreOffice recalcule SUS fórmulas y compara cada valor (8 indicadores por control,
IG globales, 5 niveles, madurez y las 11 tácticas ATT&CK) con ciberevaluador/puntuacion.py.

Uso:
    python herramientas/verificar_contra_excel.py <raiz_del_repo> <ruta_excel_original.xlsx> <carpeta_de_trabajo>

Requisitos: openpyxl y LibreOffice (soffice). Resultado esperado: solo difieren «All Policies Approved» y
«Total» del control 15, por un error de fórmula del original (=AVERAGE(K21:L27) en lugar de K21:K27).
"""
import sys, json, random, subprocess, os, math, shutil
import openpyxl
sys.path.insert(0, sys.argv[1])
from ciberevaluador import puntuacion
ORIG, D = sys.argv[2], sys.argv[3]
os.makedirs(f'{D}/in', exist_ok=True); os.makedirs(f'{D}/out', exist_ok=True)
datos = json.load(open(os.path.join(sys.argv[1], 'ciberevaluador/data/controles_v8.json'), encoding='utf-8'))
V = openpyxl.load_workbook(ORIG)['Values']
ESC = {'politica': [V.cell(r,1).value for r in range(4,9)], 'implementado': [V.cell(r,1).value for r in range(11,16)],
       'automatizado': [V.cell(r,1).value for r in range(18,23)], 'reportado': [V.cell(r,1).value for r in range(25,30)]}
COL = {'politica':6,'implementado':7,'automatizado':8,'reportado':9}
sgs = [s for c in datos['controles'] for s in c['salvaguardas']]
def escenario(k):
    rnd = random.Random(1000+k); res = {}
    for s in sgs:
        if k == 0: res[s['id']] = {d:0 for d in COL}
        elif k == 1: res[s['id']] = {d:4 for d in COL}
        elif k == 2: res[s['id']] = {d:(int(s['id'].split('.')[1]) % 5) for d in COL}
        elif k == 3:  # solo controles 1-5, resto 0
            n = int(s['id'].split('.')[0]); res[s['id']] = {d:(rnd.randint(0,4) if n<=5 else 0) for d in COL}
        else: res[s['id']] = {d:rnd.randint(0,4) for d in COL}
    return res
N = 9
for k in range(N):
    wb = openpyxl.load_workbook(ORIG); res = escenario(k)
    for c in datos['controles']:
        ws = wb[f"CSC #{c['numero']}"]
        for i, s in enumerate(c['salvaguardas']):
            for d, col in COL.items():
                if s['aplica'][d]: ws.cell(21+i, col).value = ESC[d][res[s['id']][d]]
    wb.save(f'{D}/in/e{k}.xlsx'); json.dump(res, open(f'{D}/in/e{k}.json','w'))
if not os.environ.get('SIN_LO'): subprocess.run([(shutil.which('soffice') or r'C:\Program Files\LibreOffice\program\soffice.exe'),'--headless','--calc','--convert-to','xlsx','--outdir',f'{D}/out']+[f'{D}/in/e{k}.xlsx' for k in range(N)], check=True, capture_output=True, timeout=600)
def num(v):
    return None if (v is None or isinstance(v,str)) else float(v)
fallos = 0; comparaciones = 0
def cmp(etq, esperado, obtenido):
    global fallos, comparaciones
    comparaciones += 1
    if esperado is None or obtenido is None:
        ok = esperado is None and obtenido is None
    else: ok = math.isclose(esperado, obtenido, abs_tol=1e-9)
    if not ok:
        fallos += 1
        if fallos < 40: print('  FALLO', etq, 'Excel=', esperado, 'App=', obtenido)
for k in range(N):
    res = json.load(open(f'{D}/in/e{k}.json')); r = puntuacion.calcular(datos, res)
    wb = openpyxl.load_workbook(f'{D}/out/e{k}.xlsx', data_only=True)
    for c in datos['controles']:
        ws = wb[f"CSC #{c['numero']}"]
        rc = r['controles'][str(c['numero'])]
        etiquetas = {str(ws.cell(rr,5).value).strip(): rr for rr in range(21, ws.max_row+1) if ws.cell(rr,5).value}
        mapa = {'All Policies Approved:':'politicas','All Controls Implemented:':'implementado','All Controls Automated:':'automatizado',
                'All Controls Reported:':'reportado','Total Percentage Complete:':'total'}
        for et, clave in mapa.items():
            if et in etiquetas: cmp(f"e{k} C{c['numero']} {clave}", num(ws.cell(etiquetas[et],7).value), rc[clave])
        for g in (1,2,3):
            et=f'Implementation Group #{g} Complete:'
            cmp(f"e{k} C{c['numero']} IG{g}", num(ws.cell(etiquetas[et],7).value), rc['ig'][str(g)])
        cmp(f"e{k} C{c['numero']} RiskAddressed", num(ws['E5'].value), rc['total'])
    dsh = wb['Dashboard']
    for g, row in zip((1,2,3),(16,17,18)): cmp(f'e{k} IG{g} global', num(dsh.cell(row,19).value), r['ig'][str(g)])
    for i in range(5): cmp(f'e{k} nivel{i+1}', num(dsh.cell(18+i,3).value), r['niveles'][i])
    cmp(f'e{k} madurez', num(dsh['C24'].value), r['madurez'])
    TR = {'Low':'Baja','Moderate':'Moderada','High':'Alta'}
    for i, t in enumerate(r['attack']):
        row = 4+i
        cmp(f'e{k} {t["tactica"]} prev', num(dsh.cell(row,18).value), t['preventiva'])
        cmp(f'e{k} {t["tactica"]} det', num(dsh.cell(row,19).value), t['detectiva'])
        comparaciones += 2
        for col, key in ((3,'nivel_preventiva'),(5,'nivel_detectiva')):
            if TR.get(dsh.cell(row,col).value) != t[key]:
                fallos += 1; print('  FALLO nivel', k, t['tactica'], dsh.cell(row,col).value, t[key])
    print(f'escenario {k}: madurez Excel={num(dsh["C24"].value)} App={r["madurez"]}')
print(f'COMPARACIONES={comparaciones} FALLOS={fallos}')
