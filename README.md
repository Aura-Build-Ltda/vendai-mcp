# Vend.AI para IAs (MCP)

Conecte sua conta [Vend.AI](https://vendai.me) a um cliente MCP compatível. A origem de produção é
**`https://mcp.vendai.me`**, na raiz, sem acrescentar `/mcp`. A conexão anterior não é oferecida.

## O que está disponível hoje

A origem de produção anuncia duas consultas com OAuth: `sales_summary` (resumo de vendas) e
`inventory_value` (valor do estoque). O servidor valida as permissões da conta. O repositório
contém 33 skills em português, mas isso não significa que todas as ferramentas mencionadas nelas
estão disponíveis na origem atual. Se uma ferramenta não aparecer na conexão, use o painel da
Vend.AI; não trate uma orientação da skill como operação executada.

O pacote oficial ainda está em preparação. O catálogo ampliado em revisão não é o catálogo em
produção. Veja [o épico do plugin](https://github.com/Aura-Build-Ltda/vendai-mcp/issues/1).

## Conectar

No cliente compatível, use a URL acima, entre no Auth da Vend.AI e confira o consentimento antes
de autorizar. No painel, em **Configurações → Conectar sua IA**, você pode gerenciar e revogar a
conexão. Não cole chaves nem senhas na conversa com a IA.

| Cliente | Caminho | Evidência |
|---|---|---|
| ChatGPT | Conector personalizado, se disponível na sua conta | OAuth com demo registrado no [piloto #628](https://github.com/Aura-Build-Ltda/vend-ai/issues/628); isso não é aprovação no diretório oficial. |
| Claude Code | Manifesto de marketplace presente; configuração `server_url` aponta para produção | Validação de manifesto no CI; instalar e completar OAuth ainda precisam de teste registrado. |
| Codex | Manifesto de marketplace presente | Instalar, autenticar e testar consultas ainda precisam de evidência. |
| Work, Dots e outros | Disponibilidade depende do cliente e da conta | Sem promessa de compatibilidade. |

O [aceite de produção #629](https://github.com/Aura-Build-Ltda/vend-ai/issues/629) registra OAuth
e consultas HTTPS na demo. Recursos, prompts, MCP Events e Apps devem ser validados por cliente;
não estão implícitos no sucesso de uma consulta.

Se conectou pela URL antiga, remova essa configuração do cliente e use a origem acima.
Para falhas de segurança, veja [SECURITY.md](SECURITY.md).

## Verificar o catálogo antes de publicar

Para cada perfil, compare o export revisado do Vend.AI com uma captura completa de `tools/list` da sessão OAuth de uma loja fictícia, com os escopos do catálogo de referência. Use só o corpo JSON-RPC da resposta, sem cabeçalhos, tokens ou registros de chamadas. Não faça commit da captura.

```sh
python3 scripts/verify_served_catalog.py --profile consulta --export reviewed-consulta.json --response tools-list.json
```

Repita para `operacao` e `total` com os respectivos exports e sessões. O verificador é offline: compara o conjunto exato de ferramentas, os contratos e os indicadores de leitura. Não autentica, não valida a origem da captura, não publica o pacote e não substitui o teste no cliente de destino. A prévia de duas consultas continua separada.

## Licença

[MIT](LICENSE) © Aura Build Ltda. O serviço Vend.AI é um produto à parte, com termos próprios.

### Pré-checagem do pacote único

Antes de gerar o ZIP final, prepare fora do Git um diretório com os pares `<perfil>.export.json` e `<perfil>.tools-list.json`, para `consulta`, `operacao` e `total`. Coloque apenas as skills públicas escolhidas em outro diretório, como `nome-da-skill/SKILL.md`. Não aponte para a pasta de skills privadas.

```sh
python3 scripts/verify_release_preflight.py --evidence /caminho/ensaios --skills /caminho/skills-publicas
```

A checagem falha se faltar um perfil, se contratos ou anotações divergirem, se houver arquivos extras ao lado de uma skill ou se uma referência escrita em `snake_case` não estiver disponível nos três perfis. O inventário retornado contém nomes das skills e ferramentas referenciadas, contagens e hashes; não inclui capturas nem credenciais. A checagem é offline: não autentica o cliente, não comprova a origem e não gera ou publica a release. A prévia atual permanece com duas consultas.

### Montar um candidato de revisão local

Após obter os três pares revisados, monte o ZIP **não publicado** com as skills
versionadas em `public/skills`. Não aponte para o diretório de skills do plugin,
nem copie matrizes internas, capturas ou credenciais para o repositório.

```sh
python3 scripts/build_review_candidate.py --evidence /caminho/ensaios --output /caminho/saida
```

Use um diretório de saída novo para cada execução. O pacote só aparece nele depois de
ser montado por completo; o empacotador não sobrescreve resultados anteriores.
O gate é executado pelo empacotador antes de escrever qualquer saída. Uma divergência
de ferramenta, contrato ou anotação em qualquer perfil, uma referência indisponível ou
um arquivo inesperado na pasta de skills interrompem o build. Skills com links exigem
revisão separada e não são aceitas neste empacotador. O ZIP preserva os manifestos
portáteis e a origem HTTPS canônica da prévia. Inventário com hashes, README de revisão
e checksum ficam **fora** do ZIP; o ZIP não inclui export, captura ou matriz.

Este comando verifica consistência, não autenticidade da evidência. Registre a revisão
do servidor, os clientes, a instalação e o consentimento na matriz de validação antes
de considerar uma release. O comando não publica, não submete e não muda versões ou
manifestos Claude/Codex. Testes locais usam contratos fictícios e não provam catálogo ativo.
