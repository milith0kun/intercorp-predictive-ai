# Investigaciones relacionadas (2026)

Diez artículos recientes y su relación con este proyecto. **Los resúmenes se basan solo en el
*abstract* de cada artículo**, no en el texto completo; las cifras son las que declaran sus autores y
no son comparables con las nuestras (otros mercados, datos y objetivos). El modelo del proyecto no
reproduce ninguno de estos métodos: la columna «Relación» indica coincidencias.

| N.º | Investigación | Tema | Relación con el proyecto |
|---|---|---|---|
| 1 | [Yan et al.](https://doi.org/10.3390/e28010084) | ensambles y fusión de árboles | **muy cercana**: Random Forest, XGBoost, LightGBM y voto |
| 2 | [Zhang et al.](https://doi.org/10.1007/s44443-026-00551-7) | medias exponenciales y red de dos ramas | parcial: usamos EMA sin mirar el futuro |
| 3 | [Liao et al.](https://doi.org/10.3390/e28050548) | wavelet y red espaciotemporal | parcial: usamos una wavelet de Haar simplificada |
| 4 | [Zhu et al.](https://doi.org/10.3390/info17060548) | selección entre LSTM y Random Forest | parcial: Random Forest y dirección del precio |
| 5 | [Aljrise et al.](https://doi.org/10.3390/math14173216) | noticias y precios | parcial: *walk-forward* y *bootstrap* por bloques |
| 6 | [Friday et al.](https://doi.org/10.1186/s40537-026-01390-z) | sentimiento en Twitter | pendiente: no usamos texto |
| 7 | [Wang et al.](https://doi.org/10.1038/s41598-026-43381-3) | fusión de fuentes con confianza | pendiente: texto y calibración |
| 8 | [Zhang y Chang](https://doi.org/10.1007/s10791-026-10229-3) | imágenes GAF y CNN | pendiente: no usamos Deep Learning |
| 9 | [Han et al.](https://doi.org/10.3390/math14162888) | CNN y Transformer | pendiente: no usamos Deep Learning |
| 10 | [Fukasawa et al.](https://doi.org/10.1007/s00521-026-12118-8) | fusión multimodal en geometría hiperbólica | pendiente: texto y grafos |

## 1. Yan, Yue, Wu, He, Zhou, Hao y Li (2026), *Entropy*

*Flexible target prediction for quantitative trading in the American stock market.* Combina AdaBoost,
árbol de decisión, LightGBM, Random Forest y XGBoost mediante voto, apilado y *blending*, y añade
aprendizaje por transferencia entre acciones. Predice indicadores de *momentum* de diez acciones
tecnológicas de Estados Unidos y reporta que la transferencia obtiene el mejor desempeño.
<https://doi.org/10.3390/e28010084>

## 2. Zhang, Wang, Zheng y Guo (2026), *Journal of King Saud University – Computer and Information Sciences*

*A multi-stock market trend prediction model based on exponential decomposition and dual-stream
networks.* Separa la serie con medias móviles exponenciales en ventana móvil, para no usar el futuro,
y procesa tendencia y estacionalidad con dos redes. En cinco acciones tecnológicas de Estados Unidos
reporta 62,8 % de acierto direccional. <https://doi.org/10.1007/s44443-026-00551-7>

## 3. Liao, Wang, Wang, Liao y Lai (2026), *Entropy*

*Wavelet-decoupled spatiotemporal network for stock return prediction.* Usa la transformada wavelet
para separar fluctuaciones de corto plazo y tendencias de largo plazo, y modela la propagación de
información entre acciones. Reporta mejoras sobre los métodos comparados.
<https://doi.org/10.3390/e28050548>

## 4. Zhu, Dawod, Yu y Zhou (2026), *Information*

*LSTM-RF stock prediction algorithm via short-term directional probability-based model selection.*
Elige entre una red LSTM y un Random Forest según su acierto en las 60 jornadas anteriores. En nueve
acciones de China (2018–2023) reporta una mejora de 2 a 5 % en acierto direccional.
<https://doi.org/10.3390/info17060548>

## 5. Aljrise, Alsulami, Alallah, Tayeb, Althabiti y Alturki (2026), *Mathematics*

*Gated news-event fusion.* Combina precios y noticias para predecir la dirección del día siguiente,
con *walk-forward*, *bootstrap* por bloques y costos de transacción en diez acciones grandes. Sus
autores concluyen que no se demuestra una ventaja consistente entre acciones.
<https://doi.org/10.3390/math14173216>

## 6. Friday, Pati y Mishra (2026), *Journal of Big Data*

*Hybrid FTG model with rank-based weighting for stock trend prediction and tweet sentiment analysis.*
Une FinBERT sobre tuits, ponderados por influencia y antigüedad, con redes TCN y GRU sobre precios.
En el dataset STOCKNET reporta más de 86 % de accuracy en la mayoría de acciones con ventanas cortas,
en un problema de dos clases. <https://doi.org/10.1186/s40537-026-01390-z>

## 7. Wang, Shaikh, Yong, Elmannai y Por (2026), *Scientific Reports*

*FusionLSTM-CNF.* Fusiona tres redes LSTM (indicadores técnicos, sentimiento de noticias y
correlaciones entre activos) según la confianza de cada una, en índices bursátiles. Reporta una
ganancia de 1,1 a 1,8 puntos de accuracy frente a arquitecturas híbridas recientes.
<https://doi.org/10.1038/s41598-026-43381-3>

## 8. Zhang y Chang (2026), *Discover Computing*

*Stock price prediction based on GAF and enhanced dual-branch CNN model.* Convierte las series en
imágenes (campos angulares de Gram) y las analiza con CNN, BiLSTM y atención en acciones de China
(2010–2024). Reporta superar a las referencias. <https://doi.org/10.1007/s10791-026-10229-3>

## 9. Han, Guo y Feng (2026), *Mathematics*

*CNN–Transformer dual-channel dynamic attention architecture.* Combina patrones locales (CNN) y
dependencias largas (Transformer) en cuatro índices. Predice precios y reporta reducir el error
absoluto medio entre 9,7 y 15,3 %. <https://doi.org/10.3390/math14162888>

## 10. Fukasawa, Murayama e Izumi (2026), *Neural Computing and Applications*

*Predicting stock price movements using hyperbolic space representation learning.* Integra precios,
noticias, comentarios de Twitter y grafos de covarianza en un espacio hiperbólico. Reporta superar a
las referencias, sobre todo con representaciones de baja dimensión.
<https://doi.org/10.1007/s00521-026-12118-8>

## Fuentes de la teoría y los algoritmos

Fama, Hasbrouck, Breiman, Friedman, Chen y Guestrin, Ke et al., Dietterich y otras: ver
[Referencias](../README.md#referencias).
