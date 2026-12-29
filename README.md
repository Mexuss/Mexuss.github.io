# Entre páginas — leitor de comics

Coleção estática inspirada na organização do [Malfoid Reader](https://narusaku.github.io/malfoid-reader/). Converte PDFs em páginas JPEG, gera capas e publica um leitor responsivo com páginas individuais, rolagem contínua, progresso salvo por capítulo, teclado, tema escuro e tela cheia.

## Gerar páginas para prévia local

Requer Python 3.10 ou superior. Coloque os **PDFs finais** em `exports/` e execute:

```powershell
.\publicar.cmd
```

O comando converte os PDFs para JPEGs e monta o leitor em `local-preview/`, sem alterar `public/`. Essa pasta está no `.gitignore`: as páginas geradas ficam apenas no computador e não são incluídas no Git.

Para importar um único arquivo de outra pasta, sem duplicá-lo:

```powershell
python scripts/publish.py "../Exports/Prologue_0-45_r01.pdf" --slug prologo --title "Prólogo"
```

Ao atualizar um capítulo, use o mesmo `--slug prologo`. Cada PDF em `exports/` vira um capítulo separado; não deixe várias revisões do mesmo capítulo nessa pasta se usar a importação em lote. A conversão padrão usa 1600 pixels de largura; use `--width 2000` se precisar de letras maiores/nitidez adicional. Arquivos sem alterações são reutilizados nas próximas conversões.

## Visualizar e validar no computador

```powershell
.\visualizar.cmd
```

O comando abre o leitor local no navegador e sincroniza `public/announcements.txt` com a prévia ao iniciar. Mantenha a janela do terminal aberta; encerre o servidor com Ctrl+C. A prévia usa apenas o catálogo e as páginas locais, sem buscar capítulos ou registrar visualizações no serviço publicado.

## Publicar no GitHub Pages

1. Crie um repositório vazio no GitHub.
2. Na pasta `repositorie`, inicialize e envie este projeto (troque a URL):

```powershell
git init -b main
git add .
git commit -m "Cria leitor de comics"
git remote add origin https://github.com/SEU-USUARIO/seu-repositorio.git
git push -u origin main
```

3. Em **Settings → Pages → Build and deployment → Source**, escolha **GitHub Actions**.
4. Na aba **Actions**, execute **Deploy GitHub Pages**, ou faça um push com alterações em `public/`. A execução fornece o endereço público.

Para atualizar o leitor do GitHub Pages, crie uma branch a partir de `main` e envie as alterações de código/configuração. Gerar uma prévia com `publicar.cmd` não altera os arquivos versionados. A publicação de novos capítulos e páginas no R2 continua sendo feita pelo repositório privado `comic-storage`, depois da validação local.

Os PDFs originais permanecem fora do Git. O workflow do site valida os arquivos e JSONs, verifica no R2 (incluindo CORS para a origem do site) cada imagem referenciada pelo catálogo e publica no GitHub Pages um artefato sem `public/chapters/`. Ele não envia imagens ao R2: a conversão e o upload de novos capítulos são responsabilidade exclusiva do repositório privado `comic-storage`.

No repositório do site, em **Settings → Secrets and variables → Actions**, configure estas variáveis se precisar substituir os padrões:

- `R2_PUBLIC_BASE_URL` (opcional): URL pública do bucket. Se não for definida, o workflow usa `https://pub-ac7ac936e8494027a81a2f48ed0235eb.r2.dev`.
- `SITE_ORIGIN` (opcional): origem HTTPS do site; o padrão é `https://mexuss.github.io`.

As credenciais de escrita do R2 não são necessárias no repositório do site; configure-as apenas no repositório privado `comic-storage`. O site funciona em subpastas de GitHub Pages.

## Personalizar

- `site.json`: nome, subtítulo e autoria. `publicar.cmd` copia essa configuração para `local-preview/site.json` na prévia.
- `public/site.json`: `catalogUrl` aponta para o `library.json` público do R2. O leitor consulta esse catálogo ao abrir e novamente a cada minuto; no CORS do bucket R2, permita `GET` e `HEAD` da origem `https://mexuss.github.io`. Se o catálogo remoto estiver indisponível, o site mantém o último catálogo disponível e mostra um aviso.
- `public/announcements.txt`: anúncios da seção “Announcements”. Comece cada anúncio com `# Título`; opcionalmente, logo abaixo, adicione uma imagem local com `![Texto alternativo](images/caminho/imagem.jpg)`. Coloque a imagem em `public/images/`. Escreva os parágrafos abaixo, separados por uma linha em branco, e repita `# Título` para adicionar outro anúncio. As imagens dos anúncios que as tiverem alternam entre direita e esquerda; os anúncios aparecem na ordem do arquivo.
- `public/index.html`: apresentação e textos da página inicial.
- `public/style.css`: cores, tipografia e layout. As fontes do Google são opcionais; há fontes locais de fallback.
- `public/library.json`: catálogo local de fallback. O catálogo ativo de novos capítulos é publicado no R2 pelo repositório privado `comic-storage`.

O progresso fica somente no navegador do visitante, sem conta ou sincronização. As imagens não são protegidas contra download. O tamanho final depende da quantidade de capítulos e deve respeitar os limites de hospedagem do GitHub Pages; não envie os PDFs grandes ao Git.

## Pastas de exports

A importacao busca PDFs em todas as subpastas. Exemplo: `exports/Wish Upon Thunder/PROLOGUE/PROLOGUE.pdf` aparece na comic `Wish Upon Thunder`, com o capitulo `PROLOGUE`. A primeira pasta identifica a comic; a pasta interna identifica o capitulo. Cada PDF vira uma entrada. Use um PDF final por pasta de capitulo para evitar entradas duplicadas. A ordenacao e natural: 2 vem antes de 10. Use prefixos 01, 02 etc. para controlar a ordem.

Execute `publicar.cmd` sem argumentos para recriar o catálogo local com os PDFs atuais. Capítulos removidos de `exports/` saem do catálogo da prévia; imagens antigas continuam no disco. A importação com caminho explícito apenas adiciona/atualiza o arquivo indicado no catálogo local.

## Chapter view counts

Create a GoatCounter site at https://www.goatcounter.com/ and enable "Allow adding visitor counts on your website" in its settings. Set `goatcounterCode` in both `site.json` and `public/site.json` to your site code (the part before `.goatcounter.com`). No token is needed. The counter records chapter opens, not completed reads or globally unique people. Opening the collection or switching pages does not increment it. Local previews are excluded. Counts start after setup; historical reads cannot be recovered. Public counts may be cached for up to four hours. Blockers or service failures may prevent counting; unavailable values display an em dash, not a fabricated zero.
