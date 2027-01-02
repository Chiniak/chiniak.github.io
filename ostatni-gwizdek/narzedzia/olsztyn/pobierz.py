# Pobiera dane planu Olsztyna z Overture Maps (publiczny S3). Wymaga pyarrow.
# Uzycie: pobierz.py istniejacy_katalog  ->  *.parquet dla generuj.py
import sys,time,pyarrow.dataset as ds,pyarrow.fs as fs,pyarrow.compute as pc,pyarrow.parquet as pq
out=sys.argv[1]
import os
s3=fs.S3FileSystem(anonymous=True,region='us-west-2',proxy_options=os.environ.get('HTTPS_PROXY'),tls_ca_file_path='/root/.ccr/ca-bundle.crt') if 'tls_ca_file_path' in (fs.S3FileSystem.__init__.__doc__ or '') else None
if s3 is None:
    fs.initialize_s3(fs.S3LogLevel.Error) if False else None
    s3=fs.S3FileSystem(anonymous=True,region='us-west-2',proxy_options=os.environ.get('HTTPS_PROXY'))
X0,Y0,X1,Y1=20.43,53.755,20.53,53.80
f=(pc.field('bbox','xmin')<X1)&(pc.field('bbox','xmax')>X0)&(pc.field('bbox','ymin')<Y1)&(pc.field('bbox','ymax')>Y0)
for th,ty,cols in [('transportation','segment',['id','geometry','subtype','class','names']),('base','water',['id','geometry','class','names']),('base','land_use',['id','geometry','class','names']),('buildings','building',['id','geometry','class','names','height','num_floors']),('base','infrastructure',['id','geometry','subtype','class','names']),('addresses','address',['geometry','number','street','sources'])]:
    if len(sys.argv)>2 and ty not in sys.argv[2:]: continue      # mozna podac same wybrane typy
    t=time.time()
    d=ds.dataset(f'overturemaps-us-west-2/release/2026-12-16.0/theme={th}/type={ty}/',filesystem=s3,format='parquet')
    tb=d.to_table(columns=cols,filter=f); pq.write_table(tb,f'{out}/{ty}.parquet'); print(ty,tb.num_rows,round(time.time()-t),flush=True)
