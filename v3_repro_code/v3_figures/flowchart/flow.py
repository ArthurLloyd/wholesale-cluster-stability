from pathlib import Path
import win32com.client as win,sys,os
D=Path(__file__).resolve().parent/'redraw'
D.mkdir(exist_ok=False)

import pymupdf as pdf
app=win.DispatchEx('Visio.InvisibleApp')
app.AlertResponse=7
try:
 doc=app.Documents.Add('')
 p=app.ActivePage
 W,H=162,65
 def setc(s,n,x):s.CellsU(n).FormulaU=str(x)
 setc(p.PageSheet,'PageWidth','162 mm');setc(p.PageSheet,'PageHeight','65 mm')
 def X(x):return x/25.4
 def Y(y):return (H-y)/25.4
 def line(points,end=True):
  pts=[]
  for x,y in points:pts.extend((X(x),Y(y)))
  import pythoncom
  s=p.DrawPolyline(pts,0)
  setc(s,'LineWeight','0.75 pt');setc(s,'LineColor','RGB(25,34,44)')
  if end:setc(s,'EndArrow',4);setc(s,'EndArrowSize',0)
  return s
 def box(x,y,w,h,t,shape='rect'):
  l=x-w/2;r=x+w/2;u=y-h/2;b=y+h/2
  if shape=='dia':s=line([(l,y),(x,u),(r,y),(x,b),(l,y)],False)
  elif shape=='in':s=line([(l+4,u),(r,u),(r-4,b),(l,b),(l+4,u)],False)
  else:s=p.DrawRectangle(X(l),Y(b),X(r),Y(u))
  if shape=='round':setc(s,'Rounding','4 mm')
  setc(s,'FillPattern',0);setc(s,'LinePattern',0 if shape=='label' else 1)
  setc(s,'LineWeight','0.75 pt');setc(s,'LineColor','RGB(25,34,44)')
  s.Text=t
  for edge in ['Top','Bottom','Left','Right']:setc(s,edge+'Margin','0 mm')
  setc(s,'Char.Size','9.5 pt');setc(s,'Char.Font','FONT("SimSun")')
  setc(s,'Char.AsianFont','FONT("SimSun")');setc(s,'Para.HorzAlign',1)
  return s
 box(12,8,21,8,'开始','round')
 box(50,8,42,10,'读取六类年度支出','in')
 box(94,8,34,10,'确定三群参考名单')
 box(139.5,8,41,10,'重抽客户并重新分群')
 line([(22.5,8),(31,8)]);line([(69,8),(77,8)]);line([(111,8),(119,8)])
 box(139.5,29,41,11,'匹配客群并计算重合度')
 line([(139.5,13),(139.5,23.5)])
 box(88,29,41,11,'汇总各群 100 轮结果')
 line([(119,29),(108.5,29)])
 box(32,29,61,19,'两项指标均达标？','dia')
 line([(67.5,29),(62.5,29)])
 box(32,54,43,10,'列为候选备货名单')
 box(88,54,41,10,'暂缓整群备货')
 line([(32,38.5),(32,49)])
 box(36,44,6,5,'是','label')
 line([(47.25,33.75),(47.25,39),(88,39),(88,49)])
 box(61,36.5,6,4,'否','label')
 box(139.5,54,36,10,'逐户核实订单','round')
 line([(108.5,54),(121.5,54)])
 line([(32,59),(32,63),(139.5,63),(139.5,59)])
 doc.SaveAs(str(D/'流程图.vsdx'))
 doc.ExportAsFixedFormat(1,str(D/'流程图.pdf'),1,0)
 doc.Close()
finally:app.Quit()
f=pdf.open(D/'流程图.pdf')
f[0].get_pixmap(dpi=600).save(D/'flow.png')
