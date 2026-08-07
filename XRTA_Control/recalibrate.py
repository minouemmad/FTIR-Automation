

import time as t
from Xeryon import *
controller = Xeryon("COM10", 115200)
axisX = controller.addAxis(Stage.XRTA,"X")
# axisY = controller.addAxis(Stage.XRTA,"-X")

controller.start()

axisX.findIndex()

#print(axisX.getUnit())

#print(axisX.startLogging())

axisX.setUnits(Units.deg)
#axisX.setDPOS(25)
#axisX.setDPOS(-5)
#print(axisX.getDPOS())
#print(axisX.getEPOS())
#for i in range(0,3):
 #   print(axisX.getDPOS())
  #  print(axisX.getEPOS())
   # axisX.step(10)

controller.stop()

#t.sleep(1)