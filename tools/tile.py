import math,sys
def ll2t(lat,lon,z):
    n=2**z; return (lon+180)/360*n,(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*n
if __name__=="__main__":
    for lat,lon in((55.3953,10.3886),(55.3945,10.345)):
        for z in(14,15,16,17,18,19): print(z,*[int(v) for v in ll2t(lat,lon,z)])
