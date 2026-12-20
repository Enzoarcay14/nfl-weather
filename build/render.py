import sys,json,os
d=open(sys.argv[2]).read().replace('</','<\\/')
t=open(sys.argv[1]).read().replace('/*DATA*/null',d,1)
open(sys.argv[3],'w').write(t)
# Second page: same template in rankings mode, written next to index.html
rk=(t.replace("/*PAGE*/'games'","'rankings'",1)
     .replace('<body>','<body class="rk-page">',1)
     .replace('<title>Game Weather, Rankings and More</title>','<title>Rankings · Game Weather</title>',1)
     .replace('<h1 class="sr" id="h1t">Game-day weather for every NFL game</h1>','<p class="sr" id="h1t"></p>',1))
open(os.path.join(os.path.dirname(sys.argv[3]) or '.','rankings.html'),'w').write(rk)
