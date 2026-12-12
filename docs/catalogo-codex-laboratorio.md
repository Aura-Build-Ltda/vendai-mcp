# Empacotamento de laboratório do catálogo MCP

Este procedimento já começa **depois** de um ensaio isolado do Vend.AI.
Ele não ativa o catálogo público, não gera a versão oficial e não autentica
uma conta no ChatGPT. A prévia portátil de duas consultas permanece separada.

1. Baixe o ZIP do ensaio autorizado do Vend.AI. Obtenha o SHA-256 publicado
   pelo CI e o **SHA completo do checkout testado**, que pode ser o merge
   temporário da PR. Não calcule o valor de referência a partir do próprio
   arquivo: isso não detectaria uma troca de origem.
2. Separe apenas os `SKILL.md` revisados, um por diretório. Não use a pasta de
   skills inteira do plugin como entrada.
3. Faça a conferência local e construa duas vezes em arquivos novos:

```sh
python3 scripts/verify_catalog_archive.py \
  --archive "$EVIDENCIA" --sha256 "$SHA256_CI" --checkout "$CHECKOUT_CI" \
  --skills "$SKILLS_REVISADAS"

for rodada in a b; do
  python3 scripts/build_codex_lab.py \
    --evidence "$EVIDENCIA" --sha256 "$SHA256_CI" --checkout "$CHECKOUT_CI" \
    --skills "$SKILLS_REVISADAS" --port 38765 --output "candidato-$rodada.lab.zip"
done
cmp candidato-a.lab.zip candidato-b.lab.zip
```

O verificador exige os três perfis, compara os contratos com as capturas
isoladas e rejeita qualquer referência de skill ausente em um dos perfis.
O inventário registra contagens e hashes, não contém os corpos capturados.
O ZIP de instalação contém só os manifestos locais, as skills indicadas e
o README: não inclui capturas, dados de loja, credenciais ou URLs públicas.

Use somente com o servidor de teste correspondente em `127.0.0.1`, dados
fictícios e um perfil Codex descartável. Esta variante sem OAuth é distinta
do ensaio OAuth no CI do Vend.AI. Validar o ZIP local não comprova instalação
em outros clientes, OAuth em um endpoint público ou aprovação do diretório.
