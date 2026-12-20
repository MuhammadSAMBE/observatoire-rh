"""Production de toutes les notes PDF."""

from observatoire import notes_bilans, notes_diagnostic, notes_documents, notes_synthese


def produire() -> None:
    for chemin in notes_bilans.produire_tout():
        print(f"  {chemin.name}")
    print(f"  {notes_synthese.ecrire().name}")
    print(f"  {notes_diagnostic.ecrire().name}")
    for chemin in notes_documents.produire_tout():
        print(f"  {chemin.name}")


if __name__ == "__main__":
    produire()
