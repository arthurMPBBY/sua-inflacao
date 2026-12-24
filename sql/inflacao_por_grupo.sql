-- Quanto cada grupo subiu nos últimos :meses meses.
--
-- Inflação não se soma, se multiplica: dois meses de 10% dão 1,10 * 1,10 = 1,21, ou 21%.
-- O SQL tem SUM, mas não tem um "multiplique tudo". O logaritmo resolve, porque transforma
-- multiplicação em soma: LN transforma, SUM soma, EXP desfaz.
WITH periodo AS (
  SELECT mes FROM ipca_geral ORDER BY mes DESC LIMIT :meses
)
SELECT
  grupo.nome,
  100 * (EXP(SUM(LN(1 + ipca_grupo.variacao / 100))) - 1) AS alta
FROM ipca_grupo
JOIN periodo ON periodo.mes = ipca_grupo.mes
JOIN grupo ON grupo.id = ipca_grupo.grupo_id
GROUP BY grupo.id
ORDER BY alta DESC;
