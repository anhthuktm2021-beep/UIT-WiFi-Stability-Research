KIEM DINH MARKOV BAC MOT VA BAC HAI - CO XET TIMESTAMP

Input: C:\Users\Admin\Downloads\TV2_Markov_Timestamp_Updated\TV2_Markov_Timestamp_Updated\data\processed\wifi_markov_internet.csv
Timestamp break rule: split if elapsed time > 2.0s.
Sub-second intervals retained: 1695; intervals < 0.75s flagged but retained.
Excluded timestamp break(s): 1
Sequence gaps: 0
Valid transitions: 8969
Triple windows used: 8938

H0: P(X[t+1] | X[t], X[t-1]) = P(X[t+1] | X[t]).
H1: the previous state adds predictive information.

LR = 919.88986090
Bootstrap reps = 1999; exceedances = 1411; p = 0.706000
AIC order 1 = 18682.3025; order 2 = 19520.4126
BIC order 1 = 21024.6646; order 2 = 28101.9758
Conclusion: Chưa đủ bằng chứng bác bỏ H0; dữ liệu chưa cho thấy cải thiện bậc hai có ý nghĩa.

Important: the 44.627-second interval L08_PUB_MOR sequence 272->273 splits the
segment. Both order-2 triple windows that cross this break are excluded:
(271,272,273) and (272,273,274). Therefore 8,940 old triples become 8,938.
The 27 positive sub-0.75-second intervals in the same session are retained
under the agreed >2s gap exclusion rule but reported as cadence warnings.
The test is a plug-in parametric bootstrap under a session-specific order-1 null;
non-rejection does not prove the first-order assumption is exactly true.
