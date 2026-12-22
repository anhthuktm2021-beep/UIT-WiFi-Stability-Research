KIEM DINH MARKOV BAC MOT SO VOI BAC HAI

Du lieu: C:\Users\Admin\Downloads\anhthuktm2021-beep-UIT-WiFi-Stability-Research-8fc0733\data\processed\wifi_markov_internet.csv
So session: 30
So quan sat hop le: 9000
So doan lien tuc: 30
So khoang gap sequence: 0
So bo ba (X[t-1], X[t], X[t+1]) duoc dung: 8940

H0: P(X[t+1] | X[t], X[t-1]) = P(X[t+1] | X[t])
H1: Thong tin X[t-1] cung giup du doan X[t+1].

Phuong phap:
- So sanh conditional log-likelihood bac 1 va bac 2 tren CUNG bo ba quan sat.
- Uoc luong ma tran Markov bac 1 rieng cho tung session de giam anh huong
  khac biet giua dia diem/buoi.
- Parametric bootstrap duoi H0 voi 1999 lan lap.
- Jeffreys smoothing alpha=0.5 chi dung de mo phong duoi H0;
  log-likelihood quan sat duoc tinh bang MLE khong lam tron.
- Khong noi session va khong noi qua khoang sequence bi khuyet.

Ket qua:
LR = 921.64551406
Bootstrap p-value = 0.654000
AIC bac 1 = 18691.059365; AIC bac 2 = 19527.413851
BIC bac 1 = 21033.495351; BIC bac 2 = 28109.247510
Mo hinh duoc BIC uu tien: ORDER_1

Ket luan:
Chua co du bang chung de bac bo H0 bac mot. Khong ket luan rang Markov bac mot chac chan dung; chi noi du lieu chua cho thay cai thien bac hai co y nghia.

LUU Y:
- Bootstrap p-value la kiem dinh plug-in theo mo hinh bac 1 rieng moi session.
- Khong bac bo H0 khong co nghia chung minh H0 dung tuyet doi.
- Ket qua nay danh gia phu thuoc bac 2; chua tu dong kiem tra cac gia dinh khac
  nhu dong nhat theo thoi gian, tinh dung yen, hay anh huong cua bien ngoai.
