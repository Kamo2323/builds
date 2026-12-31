# usage: tile e0 e1 n0 n1 step out  -> reads a UTM window from the public USGS 1 m DEM
import rasterio,numpy as np,sys
from rasterio.windows import from_bounds
from rasterio.enums import Resampling
t,e0,e1,n0,n1,step,out=sys.argv[1],*map(float,sys.argv[2:7]),sys.argv[7]
u=f'/vsicurl/https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1m/Projects/AZ_NorthEast_D23/TIFF/USGS_1M_12_{t}_AZ_NorthEast_D23.tif'
with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MULTIPLEX='YES',GDAL_NUM_THREADS='2'):
    with rasterio.open(u) as d:
        b=d.bounds;a0,a1,b0,b1=max(e0,b.left),min(e1,b.right),max(n0,b.bottom),min(n1,b.top)
        A=np.full((int((n1-n0)/step),int((e1-e0)/step)),np.nan,'f4')
        if a1>a0 and b1>b0:
            h,w=int(round((b1-b0)/step)),int(round((a1-a0)/step))
            v=d.read(1,window=from_bounds(a0,b0,a1,b1,d.transform),out_shape=(h,w),resampling=Resampling.average);v=np.where(v<-1000,np.nan,v)
            y=int(round((n1-b1)/step));x=int(round((a0-e0)/step));A[y:y+h,x:x+w]=v[:A.shape[0]-y,:A.shape[1]-x]
np.save(out,A);print(t,A.shape,np.isnan(A).mean(),np.nanmin(A),np.nanmax(A))
