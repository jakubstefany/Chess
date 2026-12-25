class StavHry():
    _SMERY = ((1, 0), (-1, 0), (0, 1), (0, -1),
              (1, 1), (1, -1), (-1, 1), (-1, -1))
    _SKOKY_JAZDCA = ((1, 2), (1, -2), (-1, 2), (-1, -2),
                     (2, 1), (2, -1), (-2, 1), (-2, -1))
    _SMERY_FIGUROK = {"R": _SMERY[:4], "B": _SMERY[4:],
                      "Q": _SMERY, "N": _SKOKY_JAZDCA}

    def __init__(self):
        self.sachovnica = [
                ["bR", "bN", "bB", "bQ", "bK", "bB", "bN", "bR"],
                ["bP", "bP", "bP", "bP", "bP", "bP", "bP", "bP"],
                ["--", "--", "--", "--", "--", "--", "--", "--"],
                ["--", "--", "--", "--", "--", "--", "--", "--"],
                ["--", "--", "--", "--", "--", "--", "--", "--"],
                ["--", "--", "--", "--", "--", "--", "--", "--"],
                ["wP", "wP", "wP", "wP", "wP", "wP", "wP", "wP"],
                ["wR", "wN", "wB", "wQ", "wK", "wB", "wN", "wR"]
            ]
        # King positions are (x, y): zero-based (column, row).
        self.pozicia_bieleho_krala = (4, 7)
        self.pozicia_cierneho_krala = (4, 0)
        self.na_tahu = "w"
        self.stlpce_na_index = {"a": 0, "b": 1, "c": 2, "d": 3, "e": 4, "f": 5, "g": 6, "h": 7}
        self.riadky_na_index = {"1": 7, "2": 6, "3": 5, "4": 4, "5": 3, "6": 2, "7": 1, "8": 0}
        self.bielych = 16
        self.ciernych = 16
        self.en_passant_possible = None
        self.en_passant_sa_deje = False
        self.biely_kral_pohyb = False
        self.cierny_kral_pohyb = False
        self.biela_lava_veza_rosada_zakazana = False
        self.biela_prava_veza_rosada_zakazana = False
        self.cierna_lava_veza_rosada_zakazana = False
        self.cierna_prava_veza_rosada_zakazana = False
        self.rosada_sa_deje = False
        self.promocia_y_start = None
        self.promocia_x_start = None
        self.promocia_y_ciel = None
        self.promocia_x_ciel = None
        self.hra_skoncila = False
        self.vysledok_hry = None
        self.pocet_poltahov = 0
        self.historia_pozicii = {self._kluc_pozicie(): 1}

    @property
    def promocia_caka(self):
        return self.promocia_y_start is not None

    @property
    def moznosti_promocie(self):
        if not self.promocia_caka:
            return ()
        return tuple(self.na_tahu + typ for typ in ("Q", "R", "B", "N"))

    def je_kral_v_sachu(self, farba, detail=False):
        """Return a boolean or up to two attackers at the stored king position."""
        if farba == "w":
            king_x, king_y = self.pozicia_bieleho_krala
            nepriatel = "b"
        else:
            king_x, king_y = self.pozicia_cierneho_krala
            nepriatel = "w"
        smer_pesiaka = -1 if nepriatel == "w" else 1
        utocnici = [] if detail else None

        for a, b in self._SMERY:
            i = 1
            while True:
                x = king_x + a * i
                y = king_y + b * i
                if not (0 <= x <= 7 and 0 <= y <= 7):
                    break
                figurka = self.sachovnica[y][x]
                if figurka == "--":
                    i += 1
                    continue
                if figurka[0] == nepriatel:
                    typ = figurka[1]
                    diagonala = a != 0 and b != 0
                    if (typ == "Q" or
                        (typ == "R" and not diagonala) or
                        (typ == "B" and diagonala) or
                        (i == 1 and typ == "K") or
                        (i == 1 and typ == "P" and diagonala and king_y - y == smer_pesiaka)):
                        if not detail:
                            return True
                        utocnici.append((x, y))
                        if len(utocnici) == 2:
                            return utocnici
                break

        for a, b in self._SKOKY_JAZDCA:
            x = king_x + a
            y = king_y + b
            if 0 <= x <= 7 and 0 <= y <= 7 and self.sachovnica[y][x] == nepriatel + "N":
                if not detail:
                    return True
                utocnici.append((x, y))
                if len(utocnici) == 2:
                    return utocnici
        return utocnici if detail else False

    def _bezpecny_unik(self, x_start, y_start, x_ciel, y_ciel):
        povodny_en_passant = self.en_passant_sa_deje
        povodna_rosada = self.rosada_sa_deje
        self.en_passant_sa_deje = False
        self.rosada_sa_deje = False
        try:
            return (self.dokaze_figurka_ten_tah(y_start, x_start, y_ciel, x_ciel)
                    and self._simuluj_bezpecnost_tahu(x_start, y_start, x_ciel, y_ciel,
                                                     self.en_passant_sa_deje))
        finally:
            self.en_passant_sa_deje = povodny_en_passant
            self.rosada_sa_deje = povodna_rosada

    def _unik_na_pole(self, farba, x_ciel, y_ciel, zajatie):
        """Try non-king captures or blocks by searching outward from the target."""
        if zajatie and self.sachovnica[y_ciel][x_ciel][1] == "K":
            return False
        for dx, dy in self._SMERY:
            x, y = x_ciel + dx, y_ciel + dy
            while 0 <= x <= 7 and 0 <= y <= 7:
                figurka = self.sachovnica[y][x]
                if figurka != "--":
                    typ = "B" if dx and dy else "R"
                    if (figurka in (farba + "Q", farba + typ)
                            and self._bezpecny_unik(x, y, x_ciel, y_ciel)):
                        return True
                    break
                x += dx
                y += dy

        for dx, dy in self._SKOKY_JAZDCA:
            x, y = x_ciel + dx, y_ciel + dy
            if (0 <= x <= 7 and 0 <= y <= 7 and self.sachovnica[y][x] == farba + "N"
                    and self._bezpecny_unik(x, y, x_ciel, y_ciel)):
                return True

        smer = -1 if farba == "w" else 1
        if zajatie:
            y = y_ciel - smer
            if 0 <= y <= 7:
                for x in (x_ciel - 1, x_ciel + 1):
                    if (0 <= x <= 7 and self.sachovnica[y][x] == farba + "P"
                            and self._bezpecny_unik(x, y, x_ciel, y_ciel)):
                        return True
        else:
            for y in (y_ciel - smer, y_ciel - 2 * smer):
                if (0 <= y <= 7 and self.sachovnica[y][x_ciel] == farba + "P"
                        and self._bezpecny_unik(x_ciel, y, x_ciel, y_ciel)):
                    return True
        return False

    def je_sachmat(self, farba):
        if not self.je_kral_v_sachu(farba):
            return False

        king_x, king_y = (self.pozicia_bieleho_krala if farba == "w"
                          else self.pozicia_cierneho_krala)
        for dx, dy in self._SMERY:
            x, y = king_x + dx, king_y + dy
            if 0 <= x <= 7 and 0 <= y <= 7:
                ciel = self.sachovnica[y][x]
                if (ciel[0] != farba and ciel[1] != "K"
                        and self._bezpecny_unik(king_x, king_y, x, y)):
                    return False

        utocnici = self.je_kral_v_sachu(farba, detail=True)
        if len(utocnici) == 2:
            return True
        x_utocnik, y_utocnik = utocnici[0]
        if self._unik_na_pole(farba, x_utocnik, y_utocnik, zajatie=True):
            return False

        if self.sachovnica[y_utocnik][x_utocnik][1] in ("Q", "R", "B"):
            dx = (x_utocnik > king_x) - (x_utocnik < king_x)
            dy = (y_utocnik > king_y) - (y_utocnik < king_y)
            x, y = king_x + dx, king_y + dy
            while (x, y) != (x_utocnik, y_utocnik):
                if self.sachovnica[y][x] == "--" and self._unik_na_pole(farba, x, y, zajatie=False):
                    return False
                x += dx
                y += dy

        return not self._legalny_en_passant(farba)

    def _legalny_en_passant(self, farba):
        if self.en_passant_possible is not None:
            y_ciel, x_ciel = self.en_passant_possible
            y = y_ciel + (1 if farba == "w" else -1)
            if (0 <= y <= 7 and 0 <= y_ciel <= 7 and 0 <= x_ciel <= 7
                    and self.sachovnica[y_ciel][x_ciel] == "--"):
                for x in (x_ciel - 1, x_ciel + 1):
                    if (0 <= x <= 7 and self.sachovnica[y][x] == farba + "P"
                            and self._bezpecny_unik(x, y, x_ciel, y_ciel)):
                        return True
        return False

    def _smery_vazby(self, farba, x, y, king_x, king_y):
        figurka = self.sachovnica[y][x]
        try:
            self.sachovnica[y][x] = "--"
            utocnici = self.je_kral_v_sachu(farba, detail=True)
        finally:
            self.sachovnica[y][x] = figurka

        if not utocnici:
            return ()
        # With the king initially safe, removal can reveal only one sliding attack.
        x_utocnik, y_utocnik = utocnici[0]
        dx = (x_utocnik > king_x) - (x_utocnik < king_x)
        dy = (y_utocnik > king_y) - (y_utocnik < king_y)
        return ((dx, dy), (-dx, -dy))

    def _pesiak_ma_tah(self, farba, x, y, vazba):
        smer = -1 if farba == "w" else 1
        y_ciel = y + smer
        if not 0 <= y_ciel <= 7:
            return False

        # If the single step is blocked or off the pin line, a double step
        # cannot help. A step to the promotion rank already counts as a move.
        if ((not vazba or (0, smer) in vazba)
                and self.sachovnica[y_ciel][x] == "--"
                and (not vazba or self._bezpecny_unik(x, y, x, y_ciel))):
            return True

        for dx in (-1, 1):
            x_ciel = x + dx
            if not 0 <= x_ciel <= 7 or (vazba and (dx, smer) not in vazba):
                continue
            ciel = self.sachovnica[y_ciel][x_ciel]
            if (ciel != "--" and ciel[0] != farba and ciel[1] != "K"
                    and (not vazba or self._bezpecny_unik(x, y, x_ciel, y_ciel))):
                return True
        return False

    def je_pat(self):
        farba = self.na_tahu
        if self.je_kral_v_sachu(farba):
            return False

        king_x, king_y = (self.pozicia_bieleho_krala if farba == "w"
                          else self.pozicia_cierneho_krala)
        for dx, dy in self._SMERY:
            x, y = king_x + dx, king_y + dy
            if 0 <= x <= 7 and 0 <= y <= 7:
                ciel = self.sachovnica[y][x]
                if (ciel[0] != farba and ciel[1] != "K"
                        and self._bezpecny_unik(king_x, king_y, x, y)):
                    return False

        if self._legalny_en_passant(farba):
            return False

        for y, riadok in enumerate(self.sachovnica):
            for x, figurka in enumerate(riadok):
                if figurka[0] != farba or figurka[1] == "K":
                    continue
                typ = figurka[1]
                vazba = self._smery_vazby(farba, x, y, king_x, king_y)
                if typ == "P":
                    if self._pesiak_ma_tah(farba, x, y, vazba):
                        return False
                    continue

                # A knight offset cannot match the pin line. For a slider,
                # an occupied first square blocks access to all squares beyond it.
                for dx, dy in self._SMERY_FIGUROK[typ]:
                    if vazba and (dx, dy) not in vazba:
                        continue
                    x_ciel, y_ciel = x + dx, y + dy
                    if not (0 <= x_ciel <= 7 and 0 <= y_ciel <= 7):
                        continue
                    ciel = self.sachovnica[y_ciel][x_ciel]
                    if (ciel[0] != farba and ciel[1] != "K"
                            and (not vazba or self._bezpecny_unik(x, y, x_ciel, y_ciel))):
                        return False
        return True

    def validuj_bezpecnost_tahu(self, x_start, y_start, x_ciel, y_ciel):
        return self._simuluj_bezpecnost_tahu(x_start, y_start, x_ciel, y_ciel,
                                            self.en_passant_sa_deje)

    def _simuluj_bezpecnost_tahu(self, x_start, y_start, x_ciel, y_ciel, en_passant):
        """Check king safety by simulating a move, then restoring it."""
        figurka = self.sachovnica[y_start][x_start]
        povodny_ciel = self.sachovnica[y_ciel][x_ciel]
        if en_passant:
            povodny_pesiak = self.sachovnica[y_start][x_ciel]
        farba = figurka[0]
        pozicia_krala = None
        if figurka[1] == "K":
            pozicia_krala = "pozicia_bieleho_krala" if farba == "w" else "pozicia_cierneho_krala"
            povodna_pozicia = getattr(self, pozicia_krala)

        try:
            self.sachovnica[y_start][x_start] = "--"
            self.sachovnica[y_ciel][x_ciel] = figurka
            if en_passant:
                self.sachovnica[y_start][x_ciel] = "--"
            if pozicia_krala is not None:
                setattr(self, pozicia_krala, (x_ciel, y_ciel))
            return not self.je_kral_v_sachu(farba)
        finally:
            self.sachovnica[y_start][x_start] = figurka
            self.sachovnica[y_ciel][x_ciel] = povodny_ciel
            if en_passant:
                self.sachovnica[y_start][x_ciel] = povodny_pesiak
            if pozicia_krala is not None:
                setattr(self, pozicia_krala, povodna_pozicia)

    def _prava_rosady(self):
        return (
            not (self.biely_kral_pohyb or self.biela_lava_veza_rosada_zakazana),
            not (self.biely_kral_pohyb or self.biela_prava_veza_rosada_zakazana),
            not (self.cierny_kral_pohyb or self.cierna_lava_veza_rosada_zakazana),
            not (self.cierny_kral_pohyb or self.cierna_prava_veza_rosada_zakazana),
        )

    def _kluc_pozicie(self):
        en_passant = self.en_passant_possible if self._legalny_en_passant(self.na_tahu) else None
        return (tuple(tuple(riadok) for riadok in self.sachovnica), self.na_tahu,
                self._prava_rosady(), en_passant)

    def je_nedostatok_materialu(self):
        """Recognize the supported insufficient-material cases in one board scan."""
        farba_pola_strelca = None
        jazdec = False
        for y, riadok in enumerate(self.sachovnica):
            for x, figurka in enumerate(riadok):
                typ = figurka[1]
                if typ in ("-", "K"):
                    continue
                if typ == "B":
                    if jazdec:
                        return False
                    farba_pola = (x - y) % 2
                    if farba_pola_strelca is None:
                        farba_pola_strelca = farba_pola
                    elif farba_pola != farba_pola_strelca:
                        return False
                elif typ == "N" and not jazdec and farba_pola_strelca is None:
                    jazdec = True
                else:
                    return False
        return True

    def _dokonci_tah(self, pesiak_alebo_zajatie, stratene_pravo_rosady=False):
        self.pocet_poltahov = 0 if pesiak_alebo_zajatie else self.pocet_poltahov + 1
        self.na_tahu = "b" if self.na_tahu == "w" else "w"
        if pesiak_alebo_zajatie or stratene_pravo_rosady:
            self.historia_pozicii.clear()
        kluc = self._kluc_pozicie()
        pocet_opakovani = self.historia_pozicii.get(kluc, 0) + 1
        self.historia_pozicii[kluc] = pocet_opakovani
        self._vyhodnot_koniec_hry(pocet_opakovani)

    def _vyhodnot_koniec_hry(self, pocet_opakovani):
        if self.je_sachmat(self.na_tahu):
            self.vysledok_hry = "b" if self.na_tahu == "w" else "w"
        # Intentional simplifications: threefold repetition and 100 half-moves
        # trigger automatically; no claim is required for either draw.
        elif (self.pocet_poltahov >= 100 or pocet_opakovani >= 3
                or self.je_nedostatok_materialu() or self.je_pat()):
            self.vysledok_hry = "remiza"
        self.hra_skoncila = self.vysledok_hry is not None

    def ukoncit_hru(self):
        return self.hra_skoncila

    def prijmi_remizu(self):
        """Finish an ongoing game after both players agree to a draw."""
        if self.hra_skoncila or self.promocia_caka:
            return False
        self.hra_skoncila = True
        self.vysledok_hry = "remiza"
        return True

    def pocet_figurok_sa_meni(self,y_ciel,x_ciel):
        if self.sachovnica[y_ciel][x_ciel][0] == "w":
            self.bielych -= 1
        elif self.sachovnica[y_ciel][x_ciel][0] == "b":
            self.ciernych -= 1

    def validate_start_position(self,y,x):
        if self.na_tahu == "w" and self.sachovnica[y][x][0] == "w":
            return True
        elif self.na_tahu == "b" and self.sachovnica[y][x][0] == "b":
            return True
        else:
            return False

    def nevymazat_vlastneho(self,y_start,x_start,y_ciel,x_ciel):
        if self.sachovnica[y_start][x_start][0] == self.sachovnica[y_ciel][x_ciel][0]:
            return False
        else:
            return True

    def validuj_pesiaka(self,dy,dx,y_start,x_start):
        figurka = self.sachovnica[y_start][x_start]
        if figurka not in ("wP", "bP"):
            return False
        farba_pesiaka = figurka[0]
        smer = -1 if farba_pesiaka == "w" else 1
        startovny_riadok = 6 if farba_pesiaka == "w" else 1
        if dx == 0 and (dy == smer or (dy == 2 * smer and y_start == startovny_riadok)):
            for i in range(abs(dy)):
                pohyb = y_start + (smer * (i + 1))
                if self.sachovnica[pohyb][x_start] != "--":
                    return False
            return True

        elif abs(dx) == 1 and dy == smer:
            nove_y, nove_x = y_start + dy, x_start + dx
            ciel = self.sachovnica[nove_y][nove_x]
            if ciel != "--":
                return ciel[0] != farba_pesiaka
            nepriatelsky_pesiak = "bP" if farba_pesiaka == "w" else "wP"
            if (self.en_passant_possible == (nove_y, nove_x)
                    and self.sachovnica[y_start][nove_x] == nepriatelsky_pesiak):
                self.en_passant_sa_deje = True
                return True
        return False

    def validuj_jazdca(self,dy,dx):
        return (abs(dy) == 2 and abs(dx) == 1) or (abs(dx) == 2 and abs(dy) == 1)

    def validuj_krala(self,dy,dx):
        return (abs(dy) <= 1 and abs(dx) <= 1)

    def _pravo_rosady_veze(self, figurka, x, y):
        if x not in (0, 7):
            return None
        if figurka == "wR" and y == 7:
            return ("biela_lava_veza_rosada_zakazana" if x == 0
                    else "biela_prava_veza_rosada_zakazana")
        if figurka == "bR" and y == 0:
            return ("cierna_lava_veza_rosada_zakazana" if x == 0
                    else "cierna_prava_veza_rosada_zakazana")
        return None

    def validuj_rosadu(self, dy, dx, y_start, x_start_krala):
        if dy != 0 or abs(dx) != 2:
            return False
        riadok = self.sachovnica[y_start]
        kral = riadok[x_start_krala]
        if kral == "wK":
            domovsky_riadok = 7
            kral_pohyb = self.biely_kral_pohyb
            pozicia_krala = "pozicia_bieleho_krala"
        elif kral == "bK":
            domovsky_riadok = 0
            kral_pohyb = self.cierny_kral_pohyb
            pozicia_krala = "pozicia_cierneho_krala"
        else:
            return False
        if (x_start_krala, y_start) != (4, domovsky_riadok) or kral_pohyb:
            return False

        smer = 1 if dx > 0 else -1
        x_start_veze = 7 if smer == 1 else 0
        x_ciel_krala = x_start_krala + 2 * smer
        x_ciel_veze = x_start_krala + smer
        veza = riadok[x_start_veze]
        farba = kral[0]
        if veza != farba + "R":
            return False
        pravo_veze = self._pravo_rosady_veze(veza, x_start_veze, y_start)
        if getattr(self, pravo_veze):
            return False
        for x in range(x_ciel_veze, x_start_veze, smer):
            if riadok[x] != "--":
                return False

        povodny_ciel_krala = riadok[x_ciel_krala]
        povodny_ciel_veze = riadok[x_ciel_veze]
        povodna_pozicia = getattr(self, pozicia_krala)
        try:
            for i in range(3):
                x_krala = x_start_krala + i * smer
                if i == 1:
                    riadok[x_start_krala] = "--"
                    riadok[x_krala] = kral
                elif i == 2:
                    # The rook replaces the king on the transit square.
                    riadok[x_ciel_veze] = veza
                    riadok[x_start_veze] = "--"
                    riadok[x_krala] = kral
                setattr(self, pozicia_krala, (x_krala, y_start))
                if self.je_kral_v_sachu(farba):
                    return False
            return True
        finally:
            riadok[x_start_krala] = kral
            riadok[x_ciel_krala] = povodny_ciel_krala
            riadok[x_start_veze] = veza
            riadok[x_ciel_veze] = povodny_ciel_veze
            setattr(self, pozicia_krala, povodna_pozicia)

    def validuj_vezu(self,dy,dx,y_start,x_start):
        if dy == 0:
            if dx > 0:
                krok = 1
            elif dx < 0:
                krok = -1
            else:
                return False
            for i in range(abs(dx)-1):
                pohyb = x_start + (krok * (i + 1))
                if self.sachovnica[y_start][pohyb] != "--":
                    return False
            return True

        elif dx == 0:
            if dy > 0:
                krok = 1
            elif dy < 0:
                krok = -1
            else:
                return False
            for i in range(abs(dy)-1):
                pohyb = y_start + (krok * (i + 1))
                if self.sachovnica[pohyb][x_start] != "--":
                    return False
            return True
        else:
            return False

    def validuj_strelca(self,dy,dx,y_start,x_start):
        if abs(dy) != abs(dx) or dy == 0:
            return False
        else:
            if dy > 0:
                krok_y = 1
            elif dy < 0:
                krok_y = -1
            if dx > 0:
                krok_x = 1
            elif dx < 0:
                krok_x = -1
            for i in range(abs(dy)-1):
                pohyb_y = y_start + (krok_y * (i + 1))
                pohyb_x = x_start + (krok_x * (i + 1))
                if self.sachovnica[pohyb_y][pohyb_x] != "--":
                    return False
            return True

    def validuj_queen(self,dy,dx,y_start,x_start):
        return (self.validuj_strelca(dy,dx,y_start,x_start) or self.validuj_vezu(dy,dx,y_start,x_start))

    def en_passant_checker(self,y_start,x_start,y_ciel,x_ciel):
        # Po dokončení ťahu je figúrka na cieľovom políčku.
        figurka = self.sachovnica[y_ciel][x_ciel]
        if x_start == x_ciel and ((figurka == "wP" and (y_start, y_ciel) == (6, 4))
                                 or (figurka == "bP" and (y_start, y_ciel) == (1, 3))):
            self.en_passant_possible = ((y_start + y_ciel) // 2, x_start)
        else:
            self.en_passant_possible = None

    def dokaze_figurka_ten_tah(self,y_start,x_start,y_ciel,x_ciel,skutocny_tah=False):
        dy = y_ciel - y_start
        dx = x_ciel - x_start
        typ_figurky = self.sachovnica[y_start][x_start][-1]
        if typ_figurky == "P":
            return self.validuj_pesiaka(dy,dx,y_start,x_start)
        elif typ_figurky == "R":
            return self.validuj_vezu(dy,dx,y_start,x_start)
        elif typ_figurky == "N":
            return self.validuj_jazdca(dy,dx)
        elif typ_figurky == "B":
            return self.validuj_strelca(dy,dx,y_start,x_start)
        elif typ_figurky == "Q":
            return self.validuj_queen(dy,dx,y_start,x_start)
        elif typ_figurky == "K":
            if dy == 0 and abs(dx) == 2:
                rosada_plati = self.validuj_rosadu(dy,dx,y_start,x_start)
                if rosada_plati and skutocny_tah:
                    self.rosada_sa_deje = True
                return rosada_plati
            return self.validuj_krala(dy,dx)

    def tah(self,start,ciel):
        if self.hra_skoncila:
            return
        self.rosada_sa_deje = False
        if self.promocia_caka:
            return
        if len(start) != 2 or len(ciel) != 2:
            return
        if (start[0] not in self.stlpce_na_index or start[-1] not in self.riadky_na_index or
        ciel[0] not in self.stlpce_na_index or ciel[-1] not in self.riadky_na_index):
            return
        # tuna si len interpretujem z inputu co bude napr e2 alebo nieco take do suradnic ktorym moj velky list rozumie
        xs,ys = start[0],start[-1]
        x_start, y_start = self.stlpce_na_index[xs], self.riadky_na_index[ys]
        xc,yc = ciel[0],ciel[-1]
        x_ciel, y_ciel = self.stlpce_na_index[xc], self.riadky_na_index[yc] # konci interpretacia
        if not self.validate_start_position(y_start, x_start):
            return
        if (self.sachovnica[y_ciel][x_ciel][1] == "K"
                or not self.nevymazat_vlastneho(y_start,x_start,y_ciel,x_ciel)):
            return
        povodny_en_passant = self.en_passant_sa_deje
        self.en_passant_sa_deje = False
        try:
            if not self.dokaze_figurka_ten_tah(y_start,x_start,y_ciel,x_ciel,skutocny_tah=True):
                return
            en_passant = self.en_passant_sa_deje
            rosada = self.rosada_sa_deje
            if not rosada and not self.validuj_bezpecnost_tahu(x_start, y_start, x_ciel, y_ciel):
                return
        finally:
            self.en_passant_sa_deje = povodny_en_passant
            self.rosada_sa_deje = False

        figurka = self.sachovnica[y_start][x_start]
        posledny_riadok = 0 if self.na_tahu == "w" else 7
        if figurka[-1] == "P" and y_ciel == posledny_riadok:
            self.promocia_y_start = y_start
            self.promocia_x_start = x_start
            self.promocia_y_ciel = y_ciel
            self.promocia_x_ciel = x_ciel
            return

        povodne_prava_rosady = self._prava_rosady()
        zajatie = en_passant or self.sachovnica[y_ciel][x_ciel] != "--"
        pravo_pohnutej_veze = self._pravo_rosady_veze(figurka, x_start, y_start)
        pravo_zajatej_veze = self._pravo_rosady_veze(self.sachovnica[y_ciel][x_ciel], x_ciel, y_ciel)
        if rosada:
            smer = 1 if x_ciel > x_start else -1
            x_start_veze = 7 if smer == 1 else 0
            x_ciel_veze = x_start + smer
            veza = self.sachovnica[y_start][x_start_veze]
            pravo_pohnutej_veze = self._pravo_rosady_veze(veza, x_start_veze, y_start)
            self.sachovnica[y_start][x_start_veze] = "--"
            self.sachovnica[y_start][x_ciel_veze] = veza
        elif en_passant:
            self.pocet_figurok_sa_meni(y_start, x_ciel)
            self.sachovnica[y_start][x_ciel] = "--"
        else:
            self.pocet_figurok_sa_meni(y_ciel,x_ciel)
        self.sachovnica[y_ciel][x_ciel] = figurka
        self.sachovnica[y_start][x_start] = "--"
        if figurka == "wK":
            self.pozicia_bieleho_krala = (x_ciel, y_ciel)
            self.biely_kral_pohyb = True
        elif figurka == "bK":
            self.pozicia_cierneho_krala = (x_ciel, y_ciel)
            self.cierny_kral_pohyb = True
        if pravo_pohnutej_veze is not None:
            setattr(self, pravo_pohnutej_veze, True)
        if pravo_zajatej_veze is not None:
            setattr(self, pravo_zajatej_veze, True)
        self.en_passant_checker(y_start,x_start,y_ciel,x_ciel)
        self.en_passant_sa_deje = False
        self._dokonci_tah(figurka[1] == "P" or zajatie, povodne_prava_rosady != self._prava_rosady())

    def dokonci_promociu(self, figurka):
        if self.hra_skoncila or figurka not in self.moznosti_promocie:
            return

        y_start = self.promocia_y_start
        x_start = self.promocia_x_start
        y_ciel = self.promocia_y_ciel
        x_ciel = self.promocia_x_ciel

        pravo_zajatej_veze = self._pravo_rosady_veze(self.sachovnica[y_ciel][x_ciel], x_ciel, y_ciel)
        self.pocet_figurok_sa_meni(y_ciel, x_ciel)
        self.sachovnica[y_ciel][x_ciel] = figurka
        self.sachovnica[y_start][x_start] = "--"
        if pravo_zajatej_veze is not None:
            setattr(self, pravo_zajatej_veze, True)
        self.en_passant_checker(y_start, x_start, y_ciel, x_ciel)
        self.en_passant_sa_deje = False

        self.promocia_y_start = None
        self.promocia_x_start = None
        self.promocia_y_ciel = None
        self.promocia_x_ciel = None
        self._dokonci_tah(pesiak_alebo_zajatie=True)

    def ukaz_sachovnicu(self):
        for i in self.sachovnica:
            print(i)

    def kolobeh_hry(self):
        while True:
            self.ukaz_sachovnicu()
            if self.ukoncit_hru():
                break
            if self.promocia_caka:
                moznosti = "/".join(self.moznosti_promocie)
                self.dokonci_promociu(input(f"Promócia ({moznosti}): ").strip())
                continue
            start_input = input("start")
            ciel_input = input("ciel")
            self.tah(start_input,ciel_input)


def main():
    stavhry = StavHry()
    stavhry.kolobeh_hry()


if __name__ == "__main__":
    main()
