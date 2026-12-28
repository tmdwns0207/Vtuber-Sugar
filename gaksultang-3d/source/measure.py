# 원화와의 차이 숫자
import cv2,numpy as np
a=cv2.imread('cmp.png').astype(float); w=a.shape[1]//2; d=np.abs(cv2.GaussianBlur(a[:,:w],(0,0),3)-cv2.GaussianBlur(a[:,w:],(0,0),3)).max(2); print('평균 차이 %.2f / 크게 다른 곳 %.2f%%'%(d.mean(),(d>40).mean()*100))
