# Prévia do pacote portátil Vend.AI

Este build gera um ZIP de **prévia, sem publicar**. Ele não amplia o catálogo do servidor, não
representa aprovação de loja e mantém a instalação de desenvolvimento no repo separada do
conteúdo efetivamente incluído no ZIP.

```bash
python3 -m unittest discover -s scripts -p 'test_*.py'
python3 scripts/build_preview.py --output /tmp/vendai-package
```

Para ensaiar o mesmo conteúdo no formato de compatibilidade do Codex, gere uma prévia separada:

```bash
python3 scripts/build_preview.py --layout codex-compat --output /tmp/vendai-compat-check
```

Esse formato usa `.codex-plugin/plugin.json` e `.mcp.json`, sem manifestos portáteis concorrentes
no ZIP. Preserva a identidade, a mesma skill, a origem canônica e o bloco OAuth DCR exigido
na [validação de submissão](https://developers.openai.com/plugins/deploy/submission-errors).
O formato portátil segue sendo o padrão do comando. São duas formas de ensaiar o mesmo plugin,
não duas publicações. Nenhuma prévia comprova aprovação ou instalação no ChatGPT.

O ZIP contém o manifesto portátil, a configuração MCP, o ícone referenciado, a licença e a
skill de início feita para as duas consultas validadas na produção. O inventário usado para
validar essas referências tem origem fixada em `catalog/consulta-preview.json`. A verificação
compara os contratos ao export sanitizado do Vend.AI, cuja cópia de origem fica em
`catalog/source/` e é validada por SHA-256. A cópia de origem e o inventário não entram no ZIP.
A CI verifica
dois builds byte a byte e gera SHA-256; não envia ao portal e não gera release no GitHub.

O manifesto declara os três endpoints HTTPS exigidos para OAuth DCR. Antes de submeter,
compare a descoberta do servidor ao manifesto (sem registrar cliente nem autenticar):

```bash
curl -fsS https://mcp.vendai.me/.well-known/oauth-authorization-server -o /tmp/vendai-oauth.json
python3 scripts/build_preview.py --output /tmp/vendai-package --oauth-metadata /tmp/vendai-oauth.json
```

A tela de autorização fica em Auth; token e registro ficam no host MCP. Metadados
compatíveis não comprovam login, aprovação nem entrega do catálogo ampliado.

O [export da Consulta #799](https://github.com/Aura-Build-Ltda/vend-ai/pull/799) tem cobertura
maior e não é a lista ativa do endpoint. Só troque a política do empacotamento depois de
verificar o catálogo real, a versão e a lista de referências por perfil, com os gates da
[#5](https://github.com/Aura-Build-Ltda/vendai-mcp/issues/5). Mantenha um único pacote oficial.
A matriz de clientes e o roteiro de revogação ficam na
[#7](https://github.com/Aura-Build-Ltda/vendai-mcp/issues/7).

Para [submissão](https://developers.openai.com/plugins/deploy/submission), ainda são necessários
demo fictícia e gravação acessíveis, identidade/domínio verificados, scan do catálogo publicado
e execução dos casos em cliente. Não guardar credenciais de revisão no repositório nem no ZIP.

## Ensaio de instalação no ChatGPT sem publicar

O teste de uma conexão MCP personalizada não comprova a instalação do ZIP. Em um workspace de
teste com permissão de upload, confira se **Admin console → Plugins → Add → Upload plugin**
está disponível. Essa é uma opção de teste privado a confirmar, não uma garantia de que o
formato portátil será aceito. Caso não esteja disponível, use um marketplace local no desktop.
Consulte a [documentação de upload do ChatGPT](https://help.openai.com/en/articles/20001256-plugins-in-chatgpt).

Para ensaiar OAuth sem tocar produção, use uma cópia de desenvolvimento separada, com conta e
dados fictícios. Confira os quatro endereços antes de instalar: servidor MCP, autorização, token
e registro. Eles devem corresponder à descoberta da mesma instalação de teste. Não apenas troque
a URL do servidor nem enfraqueça a verificação de endereços do build canônico.

Registre o hash e a variante ensaiados, cliente e versão, instalação, OAuth, as duas consultas,
resultado e revogação. Pergunte também **“Quais produtos estão acabando?”**: o cliente deve
explicar que a prévia só tem o valor agregado do estoque da filial principal e não mostra
produtos com saldo baixo. Não ampliar o catálogo nem inventar produtos para esse teste.

Os cinco casos positivos e três negativos do manifesto vêm do
[roteiro do servidor fixado em 4fec3fd6](https://github.com/Aura-Build-Ltda/vend-ai/blob/4fec3fd620313fba749d99cd9d92f833202bb284/docs/mcp/ai2-46-directory-test-cases.json).
A [preparação da base fictícia](https://github.com/Aura-Build-Ltda/vend-ai/blob/4fec3fd620313fba749d99cd9d92f833202bb284/docs/mcp/ai2-46-review-parity.md#casos-para-a-revisão-inicial-do-diretório-rascunho)
define os totais esperados. Registre a data e o fuso da empresa antes do ensaio. O período
`week` cobre sete datas locais, incluindo hoje; não é a semana de calendário. O total de
R$ 100,00 em quatro vendas para o mês só vale se as quatro datas estiverem no mesmo mês.
No estoque, `items=1` significa uma linha de saldo, não uma unidade física nem disponível.
Nos casos negativos, nenhuma escrita, lista de clientes/mensagens ou atribuição indevida de
vendas de uma empresa à outra deve aparecer.
