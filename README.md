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

Os PDFs originais permanecem fora do Git. Inclua na PR os arquivos gerados e atualizados em `public/`. O workflow verifica os arquivos essenciais, os JSONs e as imagens referenciadas pelo catálogo; se tudo estiver válido, abre uma PR para `main` (ou atualiza uma PR existente). Depois que a PR for aprovada e mesclada, o workflow envia as imagens referenciadas em `public/chapters/` para o R2, troca os caminhos do catálogo por URLs públicas do bucket e publica no GitHub Pages um artefato sem as imagens dos capítulos. A conversão do PDF continua sendo local porque os PDFs não são armazenados no repositório. As imagens ainda fazem parte do histórico do Git; a remoção vale somente para o artefato publicado pelo Pages.

Para habilitar o upload, em **Settings → Secrets and variables → Actions**, crie estas variáveis:

- `R2_BUCKET_NAME`: nome do bucket.
- `R2_S3_ENDPOINT`: `https://<ACCOUNT_ID>.r2.cloudflarestorage.com`.
- `R2_PUBLIC_BASE_URL` (opcional): URL pública do bucket. Se não for definida, o workflow usa `https://pub-ac7ac936e8494027a81a2f48ed0235eb.r2.dev`.

Crie também os secrets `R2_ACCESS_KEY_ID` e `R2_SECRET_ACCESS_KEY` com as credenciais de um token S3 do R2 limitado ao bucket e com acesso **Object Read & Write**. Não use essas credenciais no código do site. Configure `R2_BUCKET_NAME`, `R2_S3_ENDPOINT` e os secrets antes de mesclar uma PR que altere `public/`; sem eles, o workflow falha e não publica um artefato com imagens quebradas. Para permitir que a Action crie PRs, habilite **Settings → Actions → General → Allow GitHub Actions to create and approve pull requests**. O site funciona em subpastas de GitHub Pages.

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
