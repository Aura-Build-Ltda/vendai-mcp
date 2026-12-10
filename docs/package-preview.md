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
