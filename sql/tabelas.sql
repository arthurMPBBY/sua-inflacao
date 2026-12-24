-- Os nove grupos de gasto do IPCA.
CREATE TABLE grupo (
  id    INTEGER PRIMARY KEY,  -- código do grupo no IBGE
  ordem INTEGER NOT NULL,
  nome  TEXT NOT NULL
);

-- Uma linha por grupo em cada mês. Os dois números estão em %.
CREATE TABLE ipca_grupo (
  mes      TEXT NOT NULL,     -- ano e mês juntos: 202611
  grupo_id INTEGER NOT NULL REFERENCES grupo (id),
  variacao REAL NOT NULL,     -- quanto o preço mudou no mês
  peso     REAL NOT NULL,     -- fatia do grupo no gasto médio do país
  PRIMARY KEY (mes, grupo_id)
);

-- O IPCA oficial, já pronto, para servir de comparação.
CREATE TABLE ipca_geral (
  mes      TEXT PRIMARY KEY,
  variacao REAL NOT NULL
);
