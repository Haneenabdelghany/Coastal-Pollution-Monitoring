"""Execute and verify the final discussion notebook with a clean local kernel."""
import hashlib,json,os,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
for key,folder in [('MPLCONFIGDIR','matplotlib'),('IPYTHONDIR','ipython'),('JUPYTER_RUNTIME_DIR','jupyter'),('TEMP','system'),('TMP','system')]:
    p=ROOT/'R3/tmp/final_kernel'/folder;p.mkdir(parents=True,exist_ok=True);os.environ[key]=str(p)
os.environ['PYTHONDONTWRITEBYTECODE']='1'
import nbformat
from nbclient import NotebookClient
from jupyter_client import KernelManager
from jupyter_client.kernelspec import KernelSpecManager
kernel_root=ROOT/'R3/tmp/final_kernel/kernels';kernel=kernel_root/'final-local';kernel.mkdir(parents=True,exist_ok=True)
(kernel/'kernel.json').write_text(json.dumps({'argv':[sys.executable,'-B','-m','ipykernel_launcher','-f','{connection_file}'],'display_name':'Final local Python','language':'python'}))
manager=KernelManager(kernel_name='final-local',kernel_spec_manager=KernelSpecManager(kernel_dirs=[str(kernel_root)]))
target=ROOT/'Coastal_Pollution_Monitoring_FINAL.ipynb'
nb=nbformat.read(target,as_version=4)
baseline=json.loads((ROOT/'R3/publication_preservation_baseline.json').read_text())['files']
def progress(cell,cell_index,**kwargs):
    if cell.cell_type=='code': print(f'Executing cell {cell_index+1}: {cell.id}',flush=True)
client=NotebookClient(nb,km=manager,timeout=1200,resources={'metadata':{'path':str(ROOT)}},on_cell_start=progress)
try: client.execute()
except Exception:
    nbformat.write(nb,ROOT/'R3/final_failed_execution.ipynb');raise
nbformat.validate(nb)
code=[c for c in nb.cells if c.cell_type=='code']
assert len(code)==50 and [c.execution_count for c in code]==list(range(1,51))
assert not any(o.output_type=='error' for c in code for o in c.outputs)
sources={}
for item in nb.metadata.final_edition.unchanged_scientific_code:
    name=item.source_notebook
    if name not in sources:sources[name]=nbformat.read(ROOT/name,as_version=4)
    original=sources[name].cells[item.source_cell-1];copy=nb.cells[item.final_cell-1]
    assert original.source==copy.source and original.id==copy.id
changed=[n for n,h in baseline.items() if not (ROOT/n).is_file() or hashlib.sha256((ROOT/n).read_bytes()).hexdigest()!=h]
assert not changed,changed
exports=[line.split('TEAM_RUN_EXPORT=',1)[1] for c in code for o in c.outputs if o.output_type=='stream' for line in o.text.splitlines() if line.startswith('TEAM_RUN_EXPORT=')]
assert len(exports)==1
export=Path(exports[0]).resolve();assert export.is_relative_to(ROOT/'R3/final_results')
summary=json.loads((export/'execution_summary.json').read_text())
assert summary['comparison']['runs']==15 and summary['comparison']['evaluations']==45000
assert all(item['failures']==item['errors']==0 for item in summary['r3_tests'].values())
assert summary['optional_sensitivity']['scenarios']==12 and summary['optional_sensitivity']['required_stress_reproduced']
assert summary['optional_sensitivity']['optimizer_evaluations_added']==0
nbformat.write(nb,target)
record=dict(notebook=target.name,cells=len(nb.cells),executed_code_cells=len(code),error_outputs=0,
            embedded_pngs=sum('image/png' in o.get('data',{}) for c in code for o in c.outputs),
            unchanged_scientific_code_cells=45,preexisting_files_checked=len(baseline),changed_files=changed,
            execution=summary,notebook_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),committed=False,pushed=False)
(ROOT/'R3/FINAL_NOTEBOOK_VERIFICATION.json').write_text(json.dumps(record,indent=2)+'\n')
print(f'SUCCESS: {len(code)} code cells, 45 unchanged scientific code cells, {len(baseline)} original files preserved.',flush=True)
print('Final results:',export,flush=True)
