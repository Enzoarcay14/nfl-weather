import sys,json
d=open(sys.argv[2]).read().replace('</','<\\/')
open(sys.argv[3],'w').write(open(sys.argv[1]).read().replace('/*DATA*/null',d,1))
