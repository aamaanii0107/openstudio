import glob, os

# Find the most recent eplusout.err in temp
temp = os.environ['LOCALAPPDATA'] + r'\Temp'
files = sorted(glob.glob(temp + r'\osmodel-*\resources\run\eplusout.err'), 
               key=os.path.getmtime, reverse=True)

if files:
    print("Reading:", files[0])
    with open(files[0]) as f:
        for line in f:
            if any(x in line for x in ['Severe', 'Fatal', 'severe', 'fatal']):
                print(line.rstrip())
else:
    print("No eplusout.err found")