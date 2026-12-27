
impo** re
import sys**mport json
import pathlib
import **tetime
import html.parser

ROOT =**athlib.Path(__file__).resolve().p**ent**INDEX = ROOT / "index.html"

REPO** = ROOT / "gelisim_raporu.json"

**lass HTMLInspector(html.parser.HT**Parser):

    def __init__(self):**       super().__init__()
**      self.ids = []
        self.**s_title = False

    def handle_s**rttag(self, tag, attrs):
        **tributes = dict(attrs)

        i**"id" in attributes**            self.ids.append(attri**tes["id"])

        if tag == "ti**e":
            self.has_title = **ue


def analyze(source):

    pr**lems = []

    if '<html lang="tr** not in source:
        problems.**pend("Türkçe HTML dili eksik.")

**  if 'name="description"' not in **urce:
        problems.append("Ar**a motoru açıklaması eksik.")

   **f 'rel="canonical"' not in source**        problems.append("Canonica**bağlantısı eksik.")

    if "Turk**h AI Name by Burak" not in source**        problems.append("Site**dı eksik.")

    inspector = HTML**spector()
    inspector.feed(sour**)

    duplicates = {
        ite**        for item in inspector.ids**       if inspector.ids.count(ite** > 1
    }

    if duplicates:
  **    problems.append(
            **ekrarlanan HTML kimlikleri: "
   **       + ", ".join(sorted(duplica**s))
        )

    return problem**

def improve(source):

    updat** = source

    # Eksik Türkçe dil**anımını düz**t.
    updated = re.sub(
        **<html(?![^>]*\blang=)",
        '**tml lang="tr"',
**      updated,
        count=1,
 **     flags=re.**NORECASE
    )

    # Arama motor**açıklaması ekle.
    if 'name="de**ription"' not in updated:

      **description = (
            '<met**name="description" '
            **ontent="Turkish AI Name by Burak:**
            'Türkçe yapay zekâ, **dlama ve oyun geliştirme.">'
    **  )

        updated = updated.re**ace(
            "</head>",
     **     description + "\n</head>",
 **         1
        )

    # Canon**al bağlantısı ekle.
    if 'rel="**nonical"' not in updated:

      **canonical = (
            '<link **l="canonical" '
            'href**https://burakerdemserin-lab.githu**io/'
            'burak-en-iyisi.**thub.io/">'
        )

        up**ted = updated.replace(
          **"</head>",
            canonical **"\n</head>",
            1
      **)

    return updated


def main(**

    if not INDEX.exists():
    **  print("HATA: index.html bulunam**ı.")
        return 1

    origin** = INDEX.read_text(encoding="utf-**)

    before = analyze(original)**    improved = improve(original)
**   after = analyze(improved)

   ** Yeni sürüm daha fazla sorun üret**meli.
    if len(after) > len(bef**e):
        print("Yeni sürüm kal**e kontrolünden geçemedi.")
      **return 1

    changed = improved ** original

    if changed:
      **INDEX.write_text(
            imp**ved,
            encoding="utf-8"**       )

    report = {
        **roject": "Turkish AI Name by Bura**,
        "date": datetime.dateti**.now(
            datetime.timezo**.utc
        ).isoformat(),
     ** "problems_before": before,
     ** "problems_after": after,
       **changed": changed,
        "statu**: (
            "improved" if cha**ed else "checked"
        )
    }**    REPORT.write_text(
        js**.dumps(
            report,
     **     ensure_ascii=False,
        **  indent=2
        ),
        enc**ing="utf-8"
    )

    print(json**umps(
        report,
        ens**e_ascii=False,
        indent=2
 ** ))

    return 0


if __name__ =**"__main__":
    sys.exit(main())
**
