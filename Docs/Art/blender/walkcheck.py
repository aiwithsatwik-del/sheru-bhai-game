from pathlib import Path
import bpy,os,sys,runpy,traceback,io,contextlib
root=Path(__file__).resolve().parents[3]
tmp=Path(os.environ['TEMP'])/'ride33'
check=Path(os.environ.get('SHERU_SYNC',str(root)))/'Tools/check_walk.py'
with (tmp/'walkcheck.log').open('w') as log:
 try:
  mod=runpy.run_path(str(check))
  for kind in ['walk','run','sprint']:
   with contextlib.redirect_stdout(io.StringIO()) as report:
    mod['main'](kind,str(root/'Art/Animations'/('sheru_'+kind+'.fbx')))
   print(kind,report.getvalue(),file=log,flush=True)
 except BaseException:traceback.print_exc(file=log)
