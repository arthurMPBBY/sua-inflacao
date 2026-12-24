-- Quanto cada grupo afasta a sua inflação da média do país, em pontos percentuais.
-- Usa a tabela cesta (grupo_id, gasto), com o gasto de hoje em reais.
WITH periodo AS (
  SELECT mes FROM ipca_geral ORDER BY mes DESC LIMIT :meses
),
alta AS (
  SELECT grupo_id, EXP(SUM(LN(1 + variacao / 100))) - 1 AS alta
  FROM ipca_grupo
  JOIN periodo USING (mes)
  GROUP BY grupo_id
),
-- A cesta é fixa: as mesmas compras do começo ao fim. O gasto que conhecemos é o de hoje,
-- então dividimos pelo que cada grupo subiu para saber quanto ele custava no começo.
antes AS (
  SELECT
    alta.grupo_id,
    alta.alta,
    cesta.gasto / (1 + alta.alta) AS seu,
    ipca_grupo.peso / (1 + alta.alta) AS pais
  FROM alta
  JOIN cesta USING (grupo_id)
  JOIN ipca_grupo USING (grupo_id)
  WHERE ipca_grupo.mes = (SELECT MAX(mes) FROM ipca_geral)
),
-- De reais para fatias: cada coluna passa a somar 1.
fatia AS (
  SELECT
    grupo_id,
    alta,
    seu / SUM(seu) OVER () AS sua_fatia,
    pais / SUM(pais) OVER () AS fatia_pais
  FROM antes
),
media AS (
  SELECT SUM(fatia_pais * alta) AS media FROM fatia
)
SELECT
  grupo.nome,
  100 * fatia.alta AS alta,
  100 * fatia.sua_fatia AS sua_fatia,
  100 * fatia.fatia_pais AS fatia_pais,
  -- Pesar mais num grupo só muda o resultado se ele subiu diferente da média.
  100 * (fatia.sua_fatia - fatia.fatia_pais) * (fatia.alta - media.media) AS efeito
FROM fatia
CROSS JOIN media
JOIN grupo ON grupo.id = fatia.grupo_id
ORDER BY ABS(efeito) DESC;
