# named street-level views: views.sh prefix name...   (x,n,h -> X,N,H)
declare -A V=( [birth]="1092,258,1.7,1078,243,2" [birth2]="1066,241,1.7,1082,246,2" [hj]="1030,229,1.7,1060,241,2" [quarter]="1100,285,26,1060,225,0" [mus]="1062,172,1.7,1076,200,3" [musair]="1040,150,24,1078,205,0" [raad]="925,-70,1.7,950,-60,7" [dom]="925,-120,1.7,905,-90,12" [air]="960,20,70,920,-90,5" [b1]="-880,-62,1.7,-840,-62,3" [b2]="-980,-190,36,-1060,-40,8" [trek]="-1090,-60,1.7,-1120,-20,8" )
p=$1;shift;J="document.querySelector('#hud').hidden=true;document.querySelector('#start')?.remove();const V=(x,n,h,X,N,H)=>G.view(x,G.W.ht(x,-n)+h,-n,X,G.W.ht(X,-N)+H,-N);";A="";n=0
for k in "$@";do [ $n -gt 0 ] && A="$A;;";A="$A$J${PRE}V(${V[$k]});return '$k '+G.W.c(${V[$k]%%,*},-($(echo ${V[$k]}|cut -d, -f2)))+' '+JSON.stringify(G.info())";n=$((n+1));done
timeout 75 .venv/Scripts/python tools/shot.py $p "$A" && .venv/Scripts/python tools/sheet.py $p $n 2
