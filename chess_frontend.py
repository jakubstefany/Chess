import tkinter as tk
from pathlib import Path

from chess import StavHry


VELKOST_POLICKA = 64
SIRKA_SACHOVNICE = 8 * VELKOST_POLICKA
VYSKA_SACHOVNICE = 8 * VELKOST_POLICKA
FARBA_POZADIA = "#F4F1EA"
FARBA_TEXTU = "#253128"


class SachovyFrontend:
    def __init__(self, root, engine):
        self.root = root
        self.engine = engine
        self.vybrany_start = None
        self.ponuka_remizy_od = None

        root.title("Šach")
        root.configure(bg=FARBA_POZADIA)
        root.geometry("620x660")
        root.minsize(610, 640)

        self.obsah = tk.Frame(root, bg=FARBA_POZADIA, padx=14, pady=10)
        self.obsah.pack(fill="both", expand=True)
        self.status_label = tk.Label(
            self.obsah, text="", bg=FARBA_POZADIA, fg=FARBA_TEXTU,
            font=("TkDefaultFont", 13, "bold"), anchor="w"
        )
        self.status_label.pack(fill="x", pady=(0, 8))

        self.canvas = tk.Canvas(
            self.obsah, width=9 * VELKOST_POLICKA, height=VYSKA_SACHOVNICE,
            bg=FARBA_POZADIA, highlightthickness=0
        )
        self.canvas.pack(anchor="w")
        self.canvas.bind("<Button-1>", self.klik_mysou)

        self.ovladanie = tk.Frame(self.obsah, bg=FARBA_POZADIA)
        self.ovladanie.pack(fill="x", pady=(10, 0), anchor="w")
        self.ponuka_button = tk.Button(
            self.ovladanie, text="Ponúknuť remízu", command=self.ponukni_remizu,
            font=("TkDefaultFont", 10), padx=10, pady=5
        )
        self.ponuka_button.pack(side="left")
        self.nova_hra_button = tk.Button(
            self.ovladanie, text="Nová hra", command=self.nova_hra,
            font=("TkDefaultFont", 10), padx=10, pady=5
        )
        self.nova_hra_button.pack(side="left", padx=(8, 0))

        self.ponuka_panel = tk.Frame(self.obsah, bg=FARBA_POZADIA)
        self.ponuka_label = tk.Label(
            self.ponuka_panel, text="", bg=FARBA_POZADIA,
            fg=FARBA_TEXTU, font=("TkDefaultFont", 10)
        )
        self.ponuka_label.pack(side="left", padx=(0, 8))
        self.prijmi_button = tk.Button(
            self.ponuka_panel, text="Prijať", command=self.prijmi_remizu,
            font=("TkDefaultFont", 10), padx=8
        )
        self.prijmi_button.pack(side="left")
        self.odmietni_button = tk.Button(
            self.ponuka_panel, text="Odmietnuť", command=self.odmietni_remizu,
            font=("TkDefaultFont", 10), padx=8
        )
        self.odmietni_button.pack(side="left", padx=(6, 0))

        self.alokuj_obrazky()
        self.vykresli_vsetko()

    def alokuj_obrazky(self):
        figurky = ("wP", "wR", "wN", "wB", "wQ", "wK",
                   "bP", "bR", "bN", "bB", "bQ", "bK")
        asset_dir = Path(__file__).resolve().parent / "assets"
        self.obrazky = {
            figurka: tk.PhotoImage(file=str(asset_dir / f"{figurka}.png"))
            for figurka in figurky
        }

    def text_stavu(self):
        if self.engine.hra_skoncila:
            if self.engine.vysledok_hry == "w":
                return "Šachmat – vyhral biely!"
            if self.engine.vysledok_hry == "b":
                return "Šachmat – vyhral čierny!"
            return "Koniec hry – remíza"

        farba = self.engine.na_tahu
        nazov = "Biely" if farba == "w" else "Čierny"
        if self.engine.je_kral_v_sachu(farba):
            return f"{nazov} je v šachu!"
        return f"Na ťahu: {nazov}"

    def vykresli_vsetko(self):
        if self.engine.hra_skoncila:
            self.vybrany_start = None
            self.ponuka_remizy_od = None

        self.canvas.delete("all")
        farby = ("#F0D9B5", "#779556")
        for r in range(8):
            for c in range(8):
                vybrane = self.vybrany_start == chr(c + 97) + str(8 - r)
                self.canvas.create_rectangle(
                    c * VELKOST_POLICKA, r * VELKOST_POLICKA,
                    (c + 1) * VELKOST_POLICKA, (r + 1) * VELKOST_POLICKA,
                    fill=farby[(r + c) % 2],
                    outline="#E9B949" if vybrane else "#344238",
                    width=4 if vybrane else 1
                )
                figurka = self.engine.sachovnica[r][c]
                if figurka != "--":
                    self.canvas.create_image(
                        c * VELKOST_POLICKA + VELKOST_POLICKA // 2,
                        r * VELKOST_POLICKA + VELKOST_POLICKA // 2,
                        image=self.obrazky[figurka]
                    )

        self.vykresli_moznosti_promocie()
        if hasattr(self, "status_label"):
            self.status_label.configure(text=self.text_stavu())
        self.vykresli_ponuku_remizy()

    def vykresli_moznosti_promocie(self):
        if not self.engine.promocia_caka or self.engine.hra_skoncila:
            return
        x = SIRKA_SACHOVNICE
        nazvy = {"Q": "Dáma", "R": "Veža", "B": "Strelec", "N": "Jazdec"}
        for r, figurka in enumerate(self.engine.moznosti_promocie):
            y = r * VELKOST_POLICKA
            self.canvas.create_rectangle(
                x, y, x + VELKOST_POLICKA, y + VELKOST_POLICKA,
                fill="#E8D8BD", outline="#344238", width=1
            )
            self.canvas.create_image(
                x + VELKOST_POLICKA // 2, y + VELKOST_POLICKA // 2,
                image=self.obrazky[figurka]
            )
            if hasattr(self.canvas, "create_text"):
                self.canvas.create_text(
                    x + VELKOST_POLICKA // 2, y + VELKOST_POLICKA - 5,
                    text=nazvy[figurka[1]], fill=FARBA_TEXTU,
                    font=("TkDefaultFont", 7)
                )

    def vykresli_ponuku_remizy(self):
        if not hasattr(self, "ponuka_button"):
            return
        terminal = self.engine.hra_skoncila
        promocia = self.engine.promocia_caka
        ponuka = getattr(self, "ponuka_remizy_od", None)
        if terminal or promocia or ponuka is not None:
            self.ponuka_button.configure(state="disabled")
        else:
            self.ponuka_button.configure(state="normal")

        if terminal or promocia or ponuka is None:
            self.ponuka_panel.pack_forget()
            return

        ponukajuci = "Biely" if ponuka == "w" else "Čierny"
        odpovedajuci = "Čierny" if ponuka == "w" else "Biely"
        self.ponuka_label.configure(
            text=f"{ponukajuci} ponúka remízu. {odpovedajuci}, rozhodni:"
        )
        if not self.ponuka_panel.winfo_manager():
            self.ponuka_panel.pack(anchor="w", pady=(8, 0))

    def klik_mysou(self, event):
        if self.engine.hra_skoncila or getattr(self, "ponuka_remizy_od", None) is not None:
            return
        x = event.x // VELKOST_POLICKA
        y = event.y // VELKOST_POLICKA

        if self.engine.promocia_caka:
            moznosti = self.engine.moznosti_promocie
            if x == 8 and 0 <= y < len(moznosti):
                self.engine.dokonci_promociu(moznosti[y])
                self.vybrany_start = None
                self.vykresli_vsetko()
            return

        if not (0 <= x < 8 and 0 <= y < 8):
            return
        suradnica = chr(x + 97) + str(8 - y)
        if self.vybrany_start is None:
            if self.engine.sachovnica[y][x][0] == self.engine.na_tahu:
                self.vybrany_start = suradnica
        elif self.engine.sachovnica[y][x][0] == self.engine.na_tahu:
            self.vybrany_start = suradnica
        else:
            self.engine.tah(self.vybrany_start, suradnica)
            self.vybrany_start = None
        self.vykresli_vsetko()

    def ponukni_remizu(self):
        if self.engine.hra_skoncila or self.engine.promocia_caka or self.ponuka_remizy_od is not None:
            return
        self.vybrany_start = None
        self.ponuka_remizy_od = self.engine.na_tahu
        self.vykresli_vsetko()

    def prijmi_remizu(self):
        if self.ponuka_remizy_od is None:
            return
        if self.engine.prijmi_remizu():
            self.ponuka_remizy_od = None
            self.vybrany_start = None
            self.vykresli_vsetko()

    def odmietni_remizu(self):
        if self.ponuka_remizy_od is None or self.engine.hra_skoncila:
            return
        self.ponuka_remizy_od = None
        self.vykresli_vsetko()

    def nova_hra(self):
        self.engine = StavHry()
        self.vybrany_start = None
        self.ponuka_remizy_od = None
        self.vykresli_vsetko()


if __name__ == "__main__":
    root = tk.Tk()
    aplikacia = SachovyFrontend(root, StavHry())
    root.mainloop()
