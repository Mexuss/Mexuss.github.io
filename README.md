# Entre páginas — leitor de comics

Coleção estática inspirada na organização do [Malfoid Reader](https://narusaku.github.io/malfoid-reader/). Converte PDFs em páginas JPEG, gera capas e publica um leitor responsivo com páginas individuais, rolagem contínua, progresso salvo por capítulo, teclado, tema escuro e tela cheia.

## Publicar um PDF

Requer Python 3.10 ou superior. No terminal, entre nesta pasta (`repositorie`). Na primeira execução:

```powershell
python -m pip install --target .packages -r requirements.txt
```

Coloque seus **PDFs finais** em `exports/` e execute:

```powershell
python scripts/publish.py
```

Ou importe um arquivo de outra pasta, sem precisar duplicá-lo:

```powershell
python scripts/publish.py "../Exports/Prologue_0-45_r01.pdf" --slug prologo --title "Prólogo"
```

Ao publicar uma revisão, use o mesmo `--slug prologo`: o capítulo existente será substituído e os links continuarão funcionando. Cada arquivo em `exports/` vira um capítulo separado; não deixe várias revisões do mesmo capítulo nessa pasta se usar a importação em lote. Capítulos novos entram no final da coleção. Para mudar a ordem, reordene os objetos de `public/library.json`.

Os PDFs originais ficam fora do Git. Apenas as imagens otimizadas e o catálogo são publicados. A conversão padrão usa 1600 pixels de largura; use `--width 2000` se precisar de letras maiores/nitidez adicional. Arquivos sem alterações são ignorados nas próximas conversões.

## Visualizar no computador

```powershell
python -m http.server 8000 --directory public
```

Abra http://localhost:8000. Não abra o HTML diretamente por duplo clique: o catálogo precisa de um servidor HTTP. Encerre com Ctrl+C.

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

Para atualizar: crie uma branch a partir de `main`, coloque o PDF final em `exports/`, gere as páginas e revise localmente:

```powershell
git switch main
git pull --ff-only origin main
git switch -c atualiza-site
python scripts/publish.py
git add .
git commit -m "Atualiza o site"
git push -u origin HEAD
```

Os PDFs originais permanecem fora do Git. O workflow do site valida os arquivos e JSONs, verifica no R2 (incluindo CORS para a origem do site) cada imagem referenciada pelo catálogo e publica no GitHub Pages um artefato sem `public/chapters/`. Ele não envia imagens ao R2: a conversão e o upload de novos capítulos são responsabilidade exclusiva do repositório privado `comic-storage`.

No repositório do site, em **Settings → Secrets and variables → Actions**, configure estas variáveis se precisar substituir os padrões:

- `R2_PUBLIC_BASE_URL` (opcional): URL pública do bucket. Se não for definida, o workflow usa `https://pub-ac7ac936e8494027a81a2f48ed0235eb.r2.dev`.
- `SITE_ORIGIN` (opcional): origem HTTPS do site; o padrão é `https://mexuss.github.io`.

As credenciais de escrita do R2 não são necessárias no repositório do site; configure-as apenas no repositório privado `comic-storage`. O site funciona em subpastas de GitHub Pages.

## Personalizar

- `site.json`: nome, subtítulo e autoria. Execute a conversão para copiar a configuração para `public/site.json`.
- `public/site.json`: `catalogUrl` aponta para o `library.json` público do R2. O leitor consulta esse catálogo ao abrir e novamente a cada minuto; no CORS do bucket R2, permita `GET` e `HEAD` da origem `https://mexuss.github.io`. Se o catálogo remoto estiver indisponível, o site mantém o último catálogo disponível e mostra um aviso.
- `public/index.html`: apresentação e textos da página inicial.
- `public/style.css`: cores, tipografia e layout. As fontes do Google são opcionais; há fontes locais de fallback.
- `public/library.json`: ordem e títulos dos capítulos. O importador preserva a ordem; `--title` substitui o título na atualização.
- Para remover um capítulo, remova seu objeto do catálogo e sua pasta em `public/chapters/`.

O progresso fica somente no navegador do visitante, sem conta ou sincronização. As imagens não são protegidas contra download. O tamanho final depende da quantidade de capítulos e deve respeitar os limites de hospedagem do GitHub Pages; não envie os PDFs grandes ao Git.

## Pastas de exports

A importacao busca PDFs em todas as subpastas. Exemplo: `exports/Wish Upon Thunder/PROLOGUE/PROLOGUE.pdf` aparece na comic `Wish Upon Thunder`, com o capitulo `PROLOGUE`. A primeira pasta identifica a comic; a pasta interna identifica o capitulo. Cada PDF vira uma entrada. Use um PDF final por pasta de capitulo para evitar entradas duplicadas. A ordenacao e natural: 2 vem antes de 10. Use prefixos 01, 02 etc. para controlar a ordem.

Execute `publicar.cmd` sem argumentos para sincronizar o catalogo com os PDFs atuais. Capitulos removidos de exports saem do catalogo; imagens antigas continuam no disco. A importacao com caminho explicito apenas adiciona/atualiza o arquivo indicado.

## Chapter view counts

Create a GoatCounter site at https://www.goatcounter.com/ and enable "Allow adding visitor counts on your website" in its settings. Set `goatcounterCode` in both `site.json` and `public/site.json` to your site code (the part before `.goatcounter.com`). No token is needed. The counter records chapter opens, not completed reads or globally unique people. Opening the collection or switching pages does not increment it. Local previews are excluded. Counts start after setup; historical reads cannot be recovered. Public counts may be cached for up to four hours. Blockers or service failures may prevent counting; unavailable values display an em dash, not a fabricated zero.
