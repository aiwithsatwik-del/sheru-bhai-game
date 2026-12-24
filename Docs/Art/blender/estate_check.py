from pathlib import Path
import bpy,sys,os,contextlib,runpy,traceback
root=Path(__file__).resolve().parents[3];tmp=Path(os.environ['TEMP'])
sys.path.append(os.environ['PIL_SITE'])
names=sys.argv[sys.argv.index('--')+1:]
for name in names:
 folder=root/'Art/Models'/name
 with (folder/'uv_report.txt').open('w') as log,contextlib.redirect_stdout(log):
  for i in [0,1,2]:
   path=folder/(name+('_textured.blend' if i==2 else f'_lod{i}.glb'))
   for channel in ['UV_bake','UVMap.001']:
    sys.argv=['check_uv.py',str(path),'--building','--uv',channel,'--tex',str({'mansion':2048,'gate_lion':1024,'wall_piece':512}[name]),'--picture',str(tmp/(name+str(i)+'_uv.png'))]
    print(path.name,channel,flush=True)
    try:
     with contextlib.redirect_stdout((tmp/(name+'import.log')).open('w')) as dummy:
      import io
      output=io.StringIO()
      with contextlib.redirect_stdout(output):runpy.run_path(str(Path(os.environ.get("SHERU_SYNC",str(root)))/'Tools/check_uv.py'),run_name='__main__')
     print('\n'.join(x for x in output.getvalue().splitlines() if 'INFO' not in x),flush=True)
     if i==2:
      images=[im for im in bpy.data.images if im.source=='FILE' and im.filepath]
      assert all(im.filepath.startswith('//') and Path(bpy.path.abspath(im.filepath)).exists() for im in images)
      print(len(images),'relative textures found, no missing links',flush=True)
     break
    except SystemExit as e:print(e,file=log,flush=True)
    except BaseException:traceback.print_exc(file=log);break
