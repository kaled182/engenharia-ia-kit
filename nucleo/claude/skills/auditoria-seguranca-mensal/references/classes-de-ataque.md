# Classes de ataque: o que procurar

Percorra todas. Para cada uma, registre no relatório: verificada, achado, ou não se aplica.
Base: OWASP Top 10 e as classes comuns em aplicações web.

| Classe | Fonte típica | Sumidouro a procurar | Pergunta de prova |
|---|---|---|---|
| **Injeção SQL** | parâmetro, corpo, cabeçalho | SQL montado por concatenação, f-string, `format`, `raw()` | o valor chega à query sem parâmetro ligado? |
| **Injeção de comando** | nome de arquivo, URL, campo livre | `subprocess` com `shell=True`, `os.system`, crases, `exec` | o valor entra num shell? |
| **Injeção de template** | texto do usuário | template montado a partir de texto do usuário (Jinja, ERB) | o usuário controla o template, não só os dados? |
| **XSS** | qualquer texto exibido | `v-html`, `innerHTML`, `|safe`, `html_safe`, `raw` | o texto chega ao HTML sem escape? |
| **SSRF** | URL informada, webhook, importação | cliente HTTP com URL vinda de fora | dá para pedir `169.254.169.254`, `localhost`, rede interna? |
| **Autenticação** | login, reset, token, sessão | verificação de senha, expiração, revogação | dá para entrar sem credencial válida ou reusar token velho? |
| **Autorização e IDOR** | id na rota ou no corpo | busca por id sem filtro de dono ou tenant | o usuário A lê ou muda o objeto do usuário B? |
| **CSRF** | formulário, cookie de sessão | rota que muda estado e aceita cookie sem token | outro site dispara a ação? |
| **Desserialização** | corpo, arquivo, fila | `pickle`, `yaml.load` sem `SafeLoader`, `Marshal`, `unserialize` | dados de fora viram objetos? |
| **Caminho de arquivo** | nome de arquivo, parâmetro de download | `open`, `send_file`, `join` com `..` | dá para sair da pasta permitida? |
| **Upload de arquivo** | arquivo enviado | gravação, extração de zip, servir de volta | tipo e tamanho são checados? o arquivo é servido como HTML? |
| **Segredos no código** | — | chaves, tokens, senhas em código, config, testes | há valor real versionado? (cite só arquivo:linha) |
| **Dados pessoais em log** | dados do cliente | `logger`, `print`, auditoria, mensagens de erro | o log grava documento, contato ou token? |
| **Multi-tenant / RLS** | qualquer consulta | query sem filtro de tenant; política RLS ausente | a base recusa a leitura cruzada mesmo se a app falhar? |
| **Limite de taxa** | login, reset, envio de código, rotas caras | rota sem limite | dá para tentar senhas ou gastar recursos sem freio? |
| **Dependências (CVE)** | lockfiles | pacotes com CVE conhecida | o scanner acusa? a função vulnerável é usada? |
| **CI/CD e infra** | workflows, Dockerfile, compose | segredo em log de CI, imagem como root, porta exposta, `pull_request_target` | um PR de fora roda com segredos? |
| **Prompt injection (LLM)** | texto do usuário, documento, página lida pelo modelo | ferramenta do agente que escreve, envia ou lê dados | um texto de fora faz o modelo chamar uma ferramenta perigosa? |
| **Configuração** | variáveis de ambiente, headers | `DEBUG` ligado, CORS `*`, cookies sem `Secure`/`HttpOnly`, sem CSP | a config de produção expõe algo? |

## Dicas de busca

- Comece pelos sumidouros (`grep` dos padrões da coluna 3) e suba até a fonte.
- Para IDOR, liste toda rota com `{id}` e confira o filtro de dono em cada uma.
- Para LLM, liste as ferramentas do agente e marque as que escrevem ou enviam.
- O scanner de dependências acusa pacotes. Só é achado se o código usa a parte vulnerável.
