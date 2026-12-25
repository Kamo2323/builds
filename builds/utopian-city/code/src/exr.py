"""Write small EXR pictures (half float)."""
import OpenEXR, numpy as np
def write(path, rgb): OpenEXR.File({'compression': OpenEXR.ZIP_COMPRESSION, 'type': OpenEXR.scanlineimage}, {'RGB': np.ascontiguousarray(rgb.astype(np.float16))}).write(str(path))
