"""Acquire authentic NOAA monthly SST and GODAS GRIB byte subsets; calculate D20.
Run --limit 1 for source/schema verification before the full 540-month acquisition.
All downloaded bytes, request ranges and SHA256 hashes remain auditable.
"""
from common import *
import requests,time,concurrent.futures,io,argparse,threading
import eccodes as ec
import netCDF4
from datetime import datetime,timezone
LOCAL=threading.local()

def complete_messages(p):
 data=p.read_bytes();offset=0
 while offset<len(data):
  if data[offset:offset+4]!=b'GRIB':return False
  size=int.from_bytes(data[offset+4:offset+7],'big')
  if size<12 or offset+size>len(data) or data[offset+size-4:offset+size]!=b'7777':return False
  offset+=size
 return offset==len(data)

def repair_inventory(base,ym,invpath):
 fullpath=ROOT/f'data/raw/godas/{ym}_full.grb'
 if not fullpath.exists():fullpath.write_bytes(get(base))
 if not complete_messages(fullpath):raise ValueError('Incomplete full GRIB')
 data=fullpath.read_bytes();offset=0;lines=[];number=1;selected={'pot':[],'uflx':[]}
 while offset<len(data):
  length=int.from_bytes(data[offset+4:offset+7],'big');msg=data[offset:offset+length];h=ec.codes_new_from_message(msg)
  try:
   param=ec.codes_get(h,'indicatorOfParameter');lev=ec.codes_get(h,'level');var='POT' if param==13 else 'UFLX' if param==124 else 'OTHER'
   lines.append(f'{number}:{offset}:derived:{var}:{lev} m below sea level:locally indexed')
   if param==13 and lev<=584:selected['pot'].append(msg)
   if param==124:selected['uflx'].append(msg)
  finally:ec.codes_release(h)
  offset+=length;number+=1
 invpath.write_text('\n'.join(lines)+'\n')
 for key,parts in selected.items():(ROOT/f'data/raw/godas/{ym}_{key}.grb').write_bytes(b''.join(parts))

def get(url,byte_range=None):
 error=None
 for attempt in range(6):
  try:
   headers={'User-Agent':'ENSO-course-research/1.0'}
   if byte_range:headers['Range']=f'bytes={byte_range[0]}-{byte_range[1]}'
   if not hasattr(LOCAL,'session'):LOCAL.session=requests.Session()
   r=LOCAL.session.get(url,headers=headers,timeout=(15,100));r.raise_for_status()
   if byte_range:
    a,b=byte_range
    if r.status_code!=206 or not r.headers.get('Content-Range','').startswith(f'bytes {a}-{b}/'):raise ValueError('Range response mismatch: '+str(r.headers.get('Content-Range')))
    if len(r.content)!=b-a+1:raise ValueError('Incomplete byte range')
   return r.content
  except Exception as exc:
   if isinstance(exc,requests.HTTPError) and exc.response.status_code in (401,403,404):raise
   error=exc;log.warning('Network retry %s %s: %s',attempt+1,url,str(exc)[:120]);time.sleep(min(2**attempt,15))
 raise error

def fetch(ym):
 dst=ROOT/f'data/raw/godas/{ym}.nc'
 if dst.exists():return ym,None
 base=CONFIG['sources']['godas'].format(yyyymm=ym)
 invpath=ROOT/f'data/raw/godas/{ym}.inv'
 if not invpath.exists():
  try:invpath.write_bytes(get(base+'.inv'))
  except requests.HTTPError as exc:
   if exc.response.status_code not in (403,404):raise
   # Some public inventory files are absent/unreadable while the separately
   # listed public data file remains accessible. Derive an inventory locally.
   fullpath=ROOT/f'data/raw/godas/{ym}_full.grb'
   if not fullpath.exists():fullpath.write_bytes(get(base))
   data=fullpath.read_bytes();offset=0;lines=[];number=1
   while offset<len(data):
    if data[offset:offset+4]!=b'GRIB':raise ValueError('Invalid GRIB message start')
    length=int.from_bytes(data[offset+4:offset+7],'big');msg=data[offset:offset+length];h=ec.codes_new_from_message(msg)
    try:
     param=ec.codes_get(h,'indicatorOfParameter');lev=ec.codes_get(h,'level');var='POT' if param==13 else 'UFLX' if param==124 else 'OTHER'
     lines.append(f'{number}:{offset}:derived:{var}:{lev} m below sea level:locally indexed')
    finally:ec.codes_release(h)
    offset+=length;number+=1
   invpath.write_text('\n'.join(lines)+'\n')
 inv=invpath.read_text().strip().splitlines(); records=[]
 for line in inv:
  parts=line.split(':');records.append((int(parts[1]),parts[3],parts[4]))
 pot=[i for i,(_,v,lev) in enumerate(records) if v=='POT' and float(lev.split()[0])<=584]
 uf=[i for i,(_,v,_) in enumerate(records) if v=='UFLX']
 if not pot or len(uf)!=1 or pot!=list(range(len(pot))):raise ValueError('Unexpected GRIB inventory '+ym)
 ranges=[(0,records[pot[-1]+1][0]-1),(records[uf[0]][0],records[uf[0]+1][0]-1)]
 payload=[]
 for label,rg in zip(['pot','uflx'],ranges):
  p=ROOT/f'data/raw/godas/{ym}_{label}.grb'
  if not p.exists():
   fullpath=ROOT/f'data/raw/godas/{ym}_full.grb'
   p.write_bytes(fullpath.read_bytes()[rg[0]:rg[1]+1] if fullpath.exists() else get(base,rg))
  payload.append(p)
 if not all(complete_messages(p) for p in payload):
  log.warning('Stale source inventory detected %s; deriving offsets from full public file',ym)
  repair_inventory(base,ym,invpath);return fetch(ym)
 sstpath=ROOT/f'data/raw/sst/{ym}.nc'
 if not sstpath.exists():sstpath.write_bytes(get(CONFIG['sources']['sst'].format(yyyymm=ym)))
 record={'month':ym,'godas_url':base,'ranges':ranges,'sst_url':CONFIG['sources']['sst'].format(yyyymm=ym),'sha256':{p.name:sha(p) for p in payload+[sstpath]},'utc':datetime.now(timezone.utc).isoformat()}
 return ym,record

def decode_grib(path):
 fields=[]
 with open(path,'rb') as stream:
  while True:
   h=ec.codes_grib_new_from_file(stream)
   if h is None:break
   try:
    ni=ec.codes_get(h,'Ni');nj=ec.codes_get(h,'Nj')
    val=ec.codes_get_values(h).reshape(nj,ni);miss=ec.codes_get(h,'missingValue');val[val==miss]=np.nan
    if not fields:
     lat=ec.codes_get_array(h,'latitudes').reshape(nj,ni)[:,0];lon=ec.codes_get_array(h,'longitudes').reshape(nj,ni)[0,:]
     jl=np.flatnonzero((lat>=-5)&(lat<=5));il=np.flatnonzero((lon>=120)&(lon<=280))
    fields.append((ec.codes_get(h,'level'),val[np.ix_(jl,il)],lat[jl],lon[il],ec.codes_get(h,'units'),ec.codes_get(h,'name'),ec.codes_get(h,'indicatorOfParameter')))
   finally:ec.codes_release(h)
 return fields

def process(ym,record):
 if record is None:return
 pot=decode_grib(ROOT/f'data/raw/godas/{ym}_pot.grb');uf=decode_grib(ROOT/f'data/raw/godas/{ym}_uflx.grb')[0]
 assert all(p[4]=='K' and 'temperature' in p[5].lower() and p[6]==13 for p in pot)
 assert uf[6]==124, 'Expected zonal momentum flux parameter 124'
 z=np.array([p[0] for p in pot]);a=np.stack([p[1] for p in pot])-273.15
 cross=np.isfinite(a[:-1])&np.isfinite(a[1:])&(a[:-1]>=20)&(a[1:]<20)
 first=cross.argmax(axis=0);valid=cross.any(axis=0);idx=first[None,...]
 top=np.take_along_axis(a[:-1],idx,axis=0)[0];bottom=np.take_along_axis(a[1:],idx,axis=0)[0]
 with np.errstate(invalid='ignore',divide='ignore'):d20=z[first]+(20-top)*(z[first+1]-z[first])/(bottom-top)
 d20[~valid]=np.nan
 tm=np.datetime64(f'{ym[:4]}-{ym[4:]}-01')
 ds=xr.Dataset({'d20':(('time','lat','lon'),d20[None].astype('float32'))},coords={'time':[tm],'lat':pot[0][2],'lon':pot[0][3]})
 # Momentum flux is on its original staggered grid; keep separate coordinates.
 ds['taux']=xr.DataArray(uf[1][None].astype('float32'),dims=['time','lat_u','lon_u'],coords={'time':[tm],'lat_u':uf[2],'lon_u':uf[3]})
 ds.d20.attrs={'units':'m','long_name':'20 degC potential-temperature isotherm depth','profile_max_depth_m':float(z.max())}
 ds.taux.attrs={'units':uf[4],'long_name':uf[5]}
 if not np.isfinite(d20).any() or not 0<float(np.nanmedian(d20))<400:raise ValueError('D20 sanity check failed')
 write_nc(ds,f'data/raw/godas/{ym}.nc')
 with xr.open_dataset(ROOT/f'data/raw/sst/{ym}.nc') as sd:
  record.update(sst_units=sd.sst.attrs.get('units'),sst_shape=dict(sd.sst.sizes),sst_min=float(sd.sst.min()),sst_max=float(sd.sst.max()))
 record.update(d20_min=float(np.nanmin(d20)),d20_max=float(np.nanmax(d20)),d20_missing=float(np.isnan(d20).mean()),godas_units=uf[4],godas_shape=dict(ds.sizes),multiple_crossings=int((cross.sum(0)>1).sum()))
 dump(f'data/metadata/{ym}.json',record)

def finalize():
 months=pd.date_range('1980-01-01','2024-12-01',freq='MS')
 files=[ROOT/f'data/raw/godas/{t:%Y%m}.nc' for t in months]
 if not all(p.exists() for p in files):raise ValueError('Acquisition incomplete')
 manifest=[]
 for t in months:
  ym=f'{t:%Y%m}';mp=ROOT/f'data/metadata/{ym}.json';record=json.loads(mp.read_text())
  record['godas_url']=CONFIG['sources']['godas'].format(yyyymm=ym);record['sst_url']=CONFIG['sources']['sst'].format(yyyymm=ym)
  checks={}
  for rel in [f'data/raw/godas/{ym}_pot.grb',f'data/raw/godas/{ym}_uflx.grb',f'data/raw/sst/{ym}.nc',f'data/raw/godas/{ym}.nc']:
   p=ROOT/rel;checks[rel]=sha(p)
  record['all_file_sha256']=checks;dump(f'data/metadata/{ym}.json',record);manifest.append({'month':ym,'files':checks,'godas_url':record['godas_url'],'sst_url':record['sst_url']})
 dump('data/metadata/source_manifest.json',manifest)
 # Sequential load avoids netCDF/HDF5 shared-handle thread hazards.
 gd=[];gu=[];ss=[];coords=None
 for index,(t,p) in enumerate(zip(months,files)):
  with netCDF4.Dataset(p) as ds:
   here={name:np.array(ds.variables[name][:]) for name in ['lat','lon','lat_u','lon_u']}
   if coords is None:coords=here
   else:assert all(np.array_equal(coords[name],here[name]) for name in coords),'Grid changed'
   gd.append(np.ma.filled(ds.variables['d20'][0],np.nan));gu.append(np.ma.filled(ds.variables['taux'][0],np.nan))
  with netCDF4.Dataset(ROOT/f'data/raw/sst/{t:%Y%m}.nc') as ds:
   slat=np.array(ds.variables['lat'][:]);slon=np.array(ds.variables['lon'][:]);j=np.flatnonzero((slat>=-35)&(slat<=35));i=np.flatnonzero((slon>=120)&(slon<=280));ss.append(np.ma.filled(ds.variables['sst'][0,0],np.nan)[np.ix_(j,i)])
  if (index+1)%100==0:log.info('Merged raw months %s/540',index+1)
 godas=xr.Dataset({'d20':(('time','lat','lon'),np.stack(gd)),'taux':(('time','lat_u','lon_u'),np.stack(gu))},coords={'time':months,**coords})
 godas.d20.attrs['units']='m';godas.taux.attrs['units']='N m-2'
 sst=xr.DataArray(np.stack(ss),dims=['time','lat','lon'],coords={'time':months,'lat':slat[j],'lon':slon[i]},attrs={'units':'degree_C'})
 fields={'eq_sst':sst.sel(lat=slice(-5,5)),'north':sst.sel(lat=slice(20,35),lon=slice(175,255)).where(lambda x:x.lat>20,drop=True),
 'south':sst.sel(lat=slice(-35,-20),lon=slice(175,255)).where(lambda x:x.lat<-20,drop=True),'target':sst.sel(lat=slice(-20,20)),
 'eq_taux':godas.taux.rename({'lat_u':'lat','lon_u':'lon'}),'eq_d20':godas.d20}
 report=[]
 for k,a in fields.items():
  assert len(a.time)==540 and pd.DatetimeIndex(a.time.values).to_period('M').equals(months.to_period('M'))
  clim=a.sel(time=slice('1981','2010')).groupby('time.month').mean('time');anom=(a.groupby('time.month')-clim).drop_vars('month',errors='ignore');anom.name=k
  write_nc(anom,f'data/processed/{k}.nc');write_nc(clim.rename(k),f'data/processed/{k}_climatology.nc')
  report.append({'variable':k,'months':540,'dimensions':dict(a.sizes),'min':float(a.min()),'max':float(a.max()),'missing_fraction':float(a.isnull().mean()),'units':a.attrs.get('units')})
 dump('data/metadata/data_check.json',report);log.info('DATA PREPROCESSING COMPLETE: six anomaly fields, 540 months')

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--limit',type=int);p.add_argument('--finalize-only',action='store_true');args=p.parse_args()
 if not args.finalize_only:
  months=[f'{t:%Y%m}' for t in pd.date_range('1980-01-01','2024-12-01',freq='MS')];months=months[:args.limit] if args.limit else months
  failures=[]
  with concurrent.futures.ThreadPoolExecutor(6) as ex:
   futures={ex.submit(fetch,m):m for m in months}
   for i,f in enumerate(concurrent.futures.as_completed(futures),1):
    try:
     ym,r=f.result();process(ym,r)
    except Exception as exc:
     failures.append({'month':futures[f],'error':str(exc)});log.exception('Month failed %s',futures[f])
    if i%10==0 or args.limit:log.info('acquired %s/%s, latest %s',i,len(months),ym)
  dump('data/metadata/acquisition_failures.json',failures)
  if failures:raise RuntimeError('Acquisition errors recorded; rerun resumes cached work')
 if not args.limit:finalize()
