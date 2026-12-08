"""Textes rédigés : explication de la racine, guide et page « à propos », en néerlandais, français et allemand.

Règles : écrit dans chaque langue (pas traduit mot à mot), phrases simples, aucun chiffre inventé,
pas de tiret cadratin ni demi-cadratin. Les chiffres viennent des données (pages.py) ou de render.ENERGY_TAX_NL.
Espace insécable ( ) avant « : ? ! » en français.
"""
import datetime as dt

GUIDE_UPDATED = dt.date(2026, 12, 8)
ABOUT_UPDATED = dt.date(2026, 12, 8)

# ------------------------------------------------------------------ racine : ce qu'est le prix day-ahead

HOME_EXPLAIN = {
    "nl": {
        "title": "Wat is de day-aheadprijs?",
        "body": "<p>Elke dag rond 13:00 uur zijn de stroomprijzen voor morgen bekend, voor elk kwartier apart. Dat is de "
                "day-aheadprijs: de kale groothandelsprijs, zonder belasting, netkosten of opslag van de leverancier.</p>"
                "<p>Hij telt vooral als je een dynamisch energiecontract hebt. Dan betaal je per uur of per kwartier deze "
                "prijs plus vaste kosten, en scheelt het geld om de wasmachine, de vaatwasser of de auto in de goedkope "
                "uren te laten draaien.</p>",
        "more": "Lees hoe het werkt",
    },
    "fr": {
        "title": "Qu'est-ce que le prix day-ahead ?",
        "body": "<p>Chaque jour vers 13:00, les prix de l'électricité du lendemain sont connus, pour chaque quart d'heure. "
                "C'est le prix day-ahead : le prix de gros, sans taxes, sans tarifs de réseau et sans marge du "
                "fournisseur.</p>"
                "<p>Il compte surtout pour les ménages qui ont un contrat dynamique. Leur prix suit ce prix de gros heure "
                "par heure ou par quart d'heure, avec des frais fixes en plus. Lancer le lave-linge, le lave-vaisselle ou "
                "la recharge de la voiture aux heures les moins chères fait alors baisser la facture.</p>",
        "more": "Comprendre le fonctionnement",
    },
    "de": {
        "title": "Was ist der Day-Ahead-Preis?",
        "body": "<p>Jeden Tag gegen 13:00 Uhr stehen die Strompreise für den nächsten Tag fest, für jede Viertelstunde "
                "einzeln. Das ist der Day-Ahead-Preis: der reine Börsenpreis, ohne Steuern, Netzentgelte und Aufschlag "
                "des Anbieters.</p>"
                "<p>Wichtig ist er vor allem mit einem dynamischen Stromtarif. Dann zahlst du pro Stunde oder Viertelstunde "
                "diesen Preis plus feste Kosten, und es lohnt sich, Waschmaschine, Geschirrspüler oder E-Auto in den "
                "günstigen Stunden laufen zu lassen.</p>",
        "more": "So funktioniert es",
    },
}

# ------------------------------------------------------------------ guide

# {tax} : phrase sur l'energiebelasting néerlandaise de l'année (render.ENERGY_TAX_NL), vide sinon.
GUIDE = {
    "nl": {
        "title": "Day-aheadprijs van stroom: zo werkt het | energie.sillapps.com",
        "desc": "Hoe de day-aheadveiling werkt, waarom de stroomprijs soms negatief is, hoe je de prijzen gebruikt met "
                "een dynamisch contract en wat er niet in de prijs zit.",
        "h1": "Zo werkt de day-aheadprijs van stroom",
        "crumb": "Uitleg",
        "lead": "Op deze site staan de day-aheadprijzen van stroom voor Nederland, België, Duitsland en Oostenrijk. Hier "
                "lees je waar die prijzen vandaan komen, waarom ze soms onder nul zakken, hoe je ze gebruikt met een "
                "dynamisch contract en wat er nog bij komt op je factuur.",
        "body": """
<h2>Elke dag een veiling voor morgen</h2>
<p>Stroom voor morgen wordt vandaag verhandeld. Producenten, leveranciers en grote verbruikers sturen hun biedingen naar
een stroombeurs, zoals EPEX SPOT: hoeveel stroom ze willen kopen of verkopen, en tegen welke prijs. Om 12:00 uur sluit de
inschrijving.</p>
<p>Daarna rekenen de Europese beurzen samen, in één systeem (Single Day-Ahead Coupling, SDAC), de prijs uit voor elke
prijszone. Ze houden daarbij rekening met hoeveel stroom er over de grenzen kan. De uitkomst komt meestal tussen 12:45 en
13:00 uur naar buiten. Deze site haalt de prijzen daarna op en toont ze meestal voor 14:30.</p>
<p>Nederland, België en Oostenrijk hebben elk een eigen prijszone. Duitsland deelt zijn zone met Luxemburg. Daarom kan
stroom op hetzelfde uur in buurlanden een andere prijs hebben.</p>
<h2>Per kwartier of per uur?</h2>
<p>Sinds 1 oktober 2025 heeft elk kwartier van de dag een eigen prijs. Dat zijn 96 prijzen per dag, of 92 en 100 op de
dagen dat de klok verzet wordt. Daarvoor was er één prijs per uur. Op deze site is de uurprijs het gemiddelde van de vier
kwartieren. Alle kwartierprijzen staan onder de grafiek van elke dag.</p>
<p>De beurs rekent in euro per megawattuur (EUR/MWh). Wij rekenen dat om naar cent per kilowattuur, zoals op je
factuur: 100 EUR/MWh is 10 ct/kWh.</p>
<h2>Waarom wordt de prijs negatief?</h2>
<p>De prijs zakt onder nul als er meer stroom aangeboden wordt dan er nodig is, en producenten toch blijven draaien. Dat
gebeurt vooral rond het middaguur met veel zon, bij veel wind, en op dagen met weinig verbruik, zoals in het weekend en op
feestdagen.</p>
<p>Waarom draaien ze door? Zonnepanelen op daken reageren niet op de beursprijs. Sommige centrales kunnen niet snel
stoppen en weer starten, en dat kost meer dan een paar uur stroom met verlies verkopen. En sommige producenten krijgen
steun per geproduceerde kWh, ook als de prijs negatief is.</p>
<p>Een negatieve kale prijs betekent niet dat je stroom gratis is. Belasting en de opslag van je leverancier betaal je
meestal per kWh, dus je prijs alles-in blijft vaak boven nul. Hoe vaak de prijs negatief was, zie je in de cijfers
onderaan.</p>
<h2>Een dynamisch contract: zo haal je er voordeel uit</h2>
<p>Met een dynamisch contract betaal je per uur of per kwartier de day-aheadprijs, plus belasting en een vaste opslag van
je leverancier. Je hebt er een slimme meter voor nodig (in België: een digitale meter).</p>
<ul>
<li>Kijk na 13:00 uur naar de prijzen van morgen. Op de pagina <a href="/nl/beste-tijd/">beste tijd</a>
(<a href="/be/nl/beste-tijd/">België</a>) staat per apparaat het goedkoopste blok.</li>
<li>Verschuif wat kan wachten: wasmachine, droger en vaatwasser met uitgestelde start, het laden van een elektrische
auto, de boiler, een thuisbatterij.</li>
<li>Het meeste haal je uit grote verbruikers. Een elektrische auto of een warmtepomp met boiler verbruikt genoeg om het
verschil tussen goedkope en dure uren te merken. Bij een lamp of een laptop merk je weinig.</li>
<li>Let op de dure uren. In de cijfers onderaan zie je op welk moment van de dag stroom gemiddeld het duurst was.</li>
<li>Reken over meerdere maanden. Een dynamisch contract loont als je gemiddelde prijs lager uitkomt dan met een vast
tarief. Zie <a href="/nl/archief/">alle maanden</a>.</li>
</ul>
<h2>Wat zit er niet in de prijs?</h2>
<p>De prijzen op deze site zijn kale beursprijzen. Op je factuur komt er nog bij:</p>
<ul>
<li>energiebelasting in Nederland{tax}, heffingen en accijnzen in België</li>
<li>de netkosten van je netbeheerder</li>
<li>de opslag of vaste vergoeding van je leverancier</li>
<li>btw</li>
</ul>
<p>Hoeveel dat samen is, hangt af van je land, je netbeheerder en je contract. Daarom tonen we geen prijs alles-in.</p>""",
        "tax": " ({eb} ct/kWh zonder btw in {year}, volgens de <a href=\"{url}\">Belastingdienst</a>)",
        "year_title": "De afgelopen 12 maanden in cijfers",
        "year_note": "Van {first} tot en met {last}, berekend uit de kwartierprijzen op deze site. Kale prijs, in ct/kWh.",
        "see": "Zie ook: <a href=\"/nl/over-deze-site/\">over deze site</a>, <a href=\"/nl/\">stroomprijs vandaag in "
               "Nederland</a>, <a href=\"/be/nl/\">in België</a>.",
    },
    "fr": {
        "title": "Prix day-ahead de l'électricité : comment ça marche | energie.sillapps.com",
        "desc": "Comment fonctionne l'enchère day-ahead, pourquoi le prix de l'électricité devient parfois négatif, comment "
                "en profiter avec un contrat dynamique et ce que le prix ne comprend pas.",
        "h1": "Comment fonctionne le prix day-ahead de l'électricité",
        "crumb": "Guide",
        "lead": "Ce site affiche les prix day-ahead de l'électricité pour la Belgique, ainsi que pour les Pays-Bas, "
                "l'Allemagne et l'Autriche. Voici d'où viennent ces prix, pourquoi ils passent parfois sous zéro, comment "
                "s'en servir avec un contrat dynamique et ce qui s'y ajoute sur la facture.",
        "body": """
<h2>Chaque jour, une enchère pour le lendemain</h2>
<p>L'électricité de demain se négocie aujourd'hui. Les producteurs, les fournisseurs et les gros consommateurs envoient
leurs offres à une bourse de l'électricité, comme EPEX SPOT : combien ils veulent acheter ou vendre, et à quel prix.
Les offres sont reçues jusqu'à 12:00.</p>
<p>Ensuite, les bourses européennes calculent ensemble, dans un seul système (le couplage unique journalier, SDAC), le
prix de chaque zone de prix. Elles tiennent compte de la quantité d'électricité qui peut passer les frontières. Le
résultat est publié en général entre 12:45 et 13:00. Ce site récupère alors les prix et les affiche le plus souvent avant
14:30.</p>
<p>La Belgique, les Pays-Bas et l'Autriche ont chacun leur propre zone de prix. L'Allemagne partage la sienne avec le
Luxembourg. C'est pourquoi, à la même heure, l'électricité peut avoir un prix différent d'un pays voisin à l'autre.</p>
<h2>Par quart d'heure ou par heure ?</h2>
<p>Depuis le 1er octobre 2025, chaque quart d'heure de la journée a son propre prix. Cela fait 96 prix par jour, ou 92
et 100 les jours de changement d'heure. Avant, il y avait un prix par heure. Sur ce site, le prix horaire est la moyenne
des quatre quarts d'heure. Tous les prix par quart d'heure sont sous le graphique de chaque jour.</p>
<p>La bourse compte en euros par mégawattheure (EUR/MWh). Ce site convertit en centimes par kilowattheure, comme sur la
facture : 100 EUR/MWh font 10 ct/kWh.</p>
<h2>Pourquoi le prix devient-il négatif ?</h2>
<p>Le prix passe sous zéro quand l'offre d'électricité dépasse la demande et que les producteurs continuent quand même à
produire. Cela arrive surtout vers midi quand il y a beaucoup de soleil, quand il y a beaucoup de vent, et les jours où
l'on consomme peu, comme le week-end et les jours fériés.</p>
<p>Pourquoi continuer ? Les panneaux solaires sur les toits ne réagissent pas au prix de la bourse. Certaines
centrales ne peuvent pas s'arrêter et redémarrer rapidement, et cela coûte plus cher que de vendre à perte pendant
quelques heures. Enfin, certains producteurs reçoivent une aide par kWh produit, même quand le prix est négatif.</p>
<p>Un prix de gros négatif ne veut pas dire que l'électricité est gratuite. Les taxes et la marge du fournisseur restent
en général dues pour chaque kWh, donc le prix final reste souvent au-dessus de zéro. Les chiffres en bas de page montrent
combien de temps le prix a été négatif.</p>
<h2>Contrat dynamique : comment en profiter</h2>
<p>Avec un contrat dynamique, le prix suit le prix day-ahead, heure par heure ou par quart d'heure, avec en plus les
taxes, les tarifs de réseau et une marge fixe du fournisseur. Il faut un compteur digital.</p>
<ul>
<li>Regardez les prix de demain après 13:00. La page <a href="/be/fr/meilleurs-moments/">meilleurs moments</a> donne le
créneau le moins cher pour chaque appareil.</li>
<li>Décalez ce qui peut attendre : lave-linge, sèche-linge et lave-vaisselle avec départ différé, recharge de la
voiture électrique, boiler, batterie domestique.</li>
<li>Ce sont les gros consommateurs qui font la différence. Une voiture électrique ou une pompe à chaleur avec boiler
consomme assez pour sentir l'écart entre les heures bon marché et les heures chères. Pour une lampe ou un ordinateur
portable, l'effet est minime.</li>
<li>Repérez les heures chères. Les chiffres en bas de page montrent à quel moment de la journée l'électricité était en
moyenne la plus chère.</li>
<li>Jugez sur plusieurs mois. Un contrat dynamique est intéressant si votre prix moyen reste sous celui d'un contrat
fixe. Voir <a href="/be/fr/historique/">tous les mois</a>.</li>
</ul>
<h2>Ce que le prix ne comprend pas</h2>
<p>Les prix de ce site sont des prix de gros. La facture y ajoute :</p>
<ul>
<li>les tarifs de réseau (distribution et transport)</li>
<li>les taxes et prélèvements</li>
<li>la marge ou la redevance fixe du fournisseur</li>
<li>la TVA</li>
</ul>
<p>Le total dépend de la région, du gestionnaire de réseau et du contrat. C'est pourquoi ce site n'affiche pas de prix
tout compris.</p>""",
        "tax": "",
        "year_title": "Les 12 derniers mois en chiffres",
        "year_note": "De {first} à {last}, calculé à partir des prix par quart d'heure de ce site. Prix de gros, en ct/kWh.",
        "see": "Voir aussi : <a href=\"/be/fr/a-propos/\">à propos de ce site</a>, <a href=\"/be/fr/\">prix de "
               "l'électricité aujourd'hui en Belgique</a>.",
    },
    "de": {
        "title": "Day-Ahead-Strompreis: So funktioniert er | energie.sillapps.com",
        "desc": "Wie die Day-Ahead-Auktion funktioniert, warum der Strompreis negativ wird, wie du die Preise mit einem "
                "dynamischen Tarif nutzt und was im Börsenpreis fehlt.",
        "h1": "So funktioniert der Day-Ahead-Strompreis",
        "crumb": "Ratgeber",
        "lead": "Diese Seite zeigt die Day-Ahead-Strompreise für Deutschland, Österreich, die Niederlande und Belgien. Hier "
                "steht, woher die Preise kommen, warum sie manchmal unter null fallen, wie du sie mit einem dynamischen "
                "Tarif nutzt und was auf der Rechnung noch dazukommt.",
        "body": """
<h2>Jeden Tag eine Auktion für morgen</h2>
<p>Strom für morgen wird heute gehandelt. Erzeuger, Lieferanten und große Verbraucher geben ihre Gebote an einer
Strombörse wie der EPEX SPOT ab: wie viel Strom sie kaufen oder verkaufen wollen und zu welchem Preis. Um 12:00 Uhr ist
Annahmeschluss.</p>
<p>Danach berechnen die europäischen Börsen gemeinsam in einem System (Single Day-Ahead Coupling, SDAC) den Preis für
jede Preiszone. Dabei zählt auch, wie viel Strom über die Grenzen fließen kann. Das Ergebnis kommt meist zwischen 12:45
und 13:00 Uhr. Diese Seite holt die Preise danach ab und zeigt sie meist vor 14:30 Uhr.</p>
<p>Deutschland bildet zusammen mit Luxemburg eine Preiszone. Österreich, die Niederlande und Belgien haben jeweils ihre
eigene. Deshalb kann Strom zur selben Stunde in den Nachbarländern unterschiedlich viel kosten.</p>
<h2>Viertelstunde oder Stunde?</h2>
<p>Seit dem 1. Oktober 2025 hat jede Viertelstunde des Tages einen eigenen Preis. Das sind 96 Preise pro Tag, an den
Tagen der Zeitumstellung 92 oder 100. Vorher gab es einen Preis pro Stunde. Auf dieser Seite ist der Stundenpreis der
Mittelwert der vier Viertelstunden. Alle Viertelstundenpreise stehen unter dem Diagramm jedes Tages.</p>
<p>Die Börse rechnet in Euro pro Megawattstunde (EUR/MWh). Diese Seite rechnet in Cent pro Kilowattstunde um, wie auf
der Stromrechnung: 100 EUR/MWh sind 10 ct/kWh.</p>
<h2>Warum wird der Preis negativ?</h2>
<p>Der Preis fällt unter null, wenn mehr Strom angeboten als gebraucht wird und die Erzeuger trotzdem weiterlaufen. Das
passiert vor allem mittags bei viel Sonne, bei viel Wind und an Tagen mit wenig Verbrauch wie Wochenenden und
Feiertagen.</p>
<p>Warum laufen sie weiter? Solaranlagen auf Dächern reagieren nicht auf den Börsenpreis. Manche Kraftwerke können nicht
schnell ab- und wieder anfahren, und das kostet mehr als ein paar Stunden Verkauf mit Verlust. Und manche Erzeuger
bekommen eine Förderung pro erzeugter Kilowattstunde, auch bei negativen Preisen.</p>
<p>Ein negativer Börsenpreis heißt nicht, dass Strom gratis ist. Steuern, Abgaben und der Aufschlag des Anbieters fallen
meist pro kWh weiter an, der Endpreis bleibt daher oft über null. Wie lange der Preis negativ war, zeigen die Zahlen
unten.</p>
<h2>Dynamischer Stromtarif: so nutzt du die Preise</h2>
<p>Mit einem dynamischen Tarif zahlst du pro Stunde oder Viertelstunde den Day-Ahead-Preis, dazu Netzentgelte, Steuern,
Abgaben und einen festen Aufschlag des Anbieters. Dafür brauchst du in Deutschland ein intelligentes Messsystem, in
Österreich einen Smart Meter.</p>
<ul>
<li>Schau nach 13:00 Uhr auf die Preise für morgen. Unter <a href="/de/beste-zeit/">beste Zeit</a>
(<a href="/at/beste-zeit/">Österreich</a>) steht für jedes Gerät der günstigste Block.</li>
<li>Verschiebe, was warten kann: Waschmaschine, Trockner und Geschirrspüler mit Startzeitvorwahl, das Laden des E-Autos,
den Warmwasserspeicher, einen Heimspeicher.</li>
<li>Am meisten bringen große Verbraucher. Ein E-Auto oder eine Wärmepumpe mit Warmwasserspeicher braucht genug Strom,
damit der Unterschied zwischen günstigen und teuren Stunden spürbar wird. Bei einer Lampe oder einem Laptop merkst du
kaum etwas.</li>
<li>Achte auf die teuren Stunden. Die Zahlen unten zeigen, zu welcher Tageszeit Strom im Schnitt am teuersten war.</li>
<li>Rechne über mehrere Monate. Ein dynamischer Tarif lohnt sich, wenn dein Durchschnittspreis unter dem eines festen
Tarifs bleibt. Siehe <a href="/de/verlauf/">alle Monate</a>.</li>
</ul>
<h2>Was im Preis nicht enthalten ist</h2>
<p>Die Preise auf dieser Seite sind Börsenstrompreise. Auf der Rechnung kommen dazu:</p>
<ul>
<li>Netzentgelte (in Österreich: Netzkosten)</li>
<li>Steuern und Abgaben, in Deutschland etwa Stromsteuer, Konzessionsabgabe und Umlagen</li>
<li>der Aufschlag oder die Grundgebühr des Anbieters</li>
<li>die Mehrwertsteuer (in Österreich: Umsatzsteuer)</li>
</ul>
<p>Wie viel das zusammen ist, hängt von Land, Netzbetreiber und Vertrag ab. Deshalb zeigt diese Seite keinen
Endpreis.</p>""",
        "tax": "",
        "year_title": "Die letzten 12 Monate in Zahlen",
        "year_note": "Von {first} bis {last}, berechnet aus den Viertelstundenpreisen dieser Seite. Börsenstrompreis in "
                     "ct/kWh.",
        "see": "Siehe auch: <a href=\"/de/ueber-diese-seite/\">über diese Seite</a>, <a href=\"/de/\">Strompreis heute "
               "in Deutschland</a>, <a href=\"/at/\">in Österreich</a>.",
    },
}

# ------------------------------------------------------------------ à propos

ABOUT = {
    "nl": {
        "title": "Over deze site | energie.sillapps.com",
        "desc": "Wie energie.sillapps.com maakt, waar de stroomprijzen vandaan komen, wanneer de site wordt bijgewerkt en "
                "hoe je een fout meldt.",
        "h1": "Over deze site",
        "crumb": "Over deze site",
        "body": """
<p class="lead">energie.sillapps.com toont de day-aheadprijs van stroom voor Nederland, België, Duitsland (met
Luxemburg) en Oostenrijk: per kwartier, per uur, per dag en per maand. De site is gratis, onafhankelijk en niet
officieel.</p>
<h2>Wie maakt deze site?</h2>
<p>Sillapps, de handelsnaam van Maxime Silla Pellicer, een eenmanszaak in Frankrijk die apps en websites maakt.
Contact: <a href="mailto:contact@sillapps.com">contact@sillapps.com</a>. De wettelijke gegevens staan in het
<a href="/nl/colofon/">colofon</a> en op <a href="https://sillapps.com/legal.html">sillapps.com</a>.</p>
<p>Sillapps is geen energieleverancier en heeft geen band met een leverancier, de stroombeurs, de Bundesnetzagentur of
Fraunhofer ISE. De site wordt betaald met advertenties van Google. Meer daarover in de
<a href="/nl/privacy/">privacyverklaring</a>.</p>
<h2>Waar komen de prijzen vandaan?</h2>
<p>De prijzen komen van de Bundesnetzagentur | SMARD.de en worden opgehaald via de open API van Energy-Charts
(Fraunhofer ISE). Het zijn de uitkomsten van de Europese day-aheadveiling. Ze vallen onder de licentie
<a href="https://creativecommons.org/licenses/by/4.0/deed.nl">CC BY 4.0</a>: je mag ze hergebruiken met
bronvermelding.</p>
<p>Wat deze site ermee doet: omrekenen van EUR/MWh naar ct/kWh, gemiddelden per uur, dag en maand berekenen, de
goedkoopste blokken zoeken en vergelijken met andere dagen, maanden en landen. De kwartierprijzen van elke maand kun je
downloaden als CSV, onderaan elke maandpagina, onder dezelfde licentie.</p>
<p>Een dag telt alleen mee als minstens 95% van de kwartieren bekend is. Ontbreekt er meer, dan staat dat op de pagina
van de maand. Een maandpagina verschijnt pas vanaf 7 volledige dagen.</p>
<h2>Wanneer wordt de site bijgewerkt?</h2>
<p>De site kijkt automatisch meerdere keren per dag of er nieuwe prijzen zijn: elk half uur tussen ongeveer 12:30 en
16:00 (in de zomer een uur later), want de prijzen voor morgen komen rond 13:00, en rond middernacht voor de nieuwe dag.
Meestal staan de prijzen van morgen voor 14:30 online. Op elke dagpagina staat wanneer de prijzen voor het laatst zijn
opgehaald.</p>
<h2>Een fout gezien?</h2>
<p>Stuur een mail naar <a href="mailto:contact@sillapps.com">contact@sillapps.com</a> met het adres van de pagina, de
dag en het uur, en wat er niet klopt. Je kunt de prijzen vergelijken met
<a href="https://www.energy-charts.info/">energy-charts.info</a>. We kijken het na en verbeteren het. Zit de fout in de
bron, dan melden we dat op de pagina van de maand.</p>
<p>Meer over de prijzen zelf lees je in de <a href="/nl/uitleg/">uitleg</a>.</p>""",
    },
    "fr": {
        "title": "À propos | energie.sillapps.com",
        "desc": "Qui publie energie.sillapps.com, d'où viennent les prix de l'électricité, quand le site est mis à jour et "
                "comment signaler une erreur.",
        "h1": "À propos de ce site",
        "crumb": "À propos",
        "body": """
<p class="lead">energie.sillapps.com affiche le prix day-ahead de l'électricité pour la Belgique, les Pays-Bas,
l'Allemagne (avec le Luxembourg) et l'Autriche : par quart d'heure, par heure, par jour et par mois. Le site est
gratuit, indépendant et non officiel.</p>
<h2>Qui publie ce site ?</h2>
<p>Sillapps, nom commercial de Maxime Silla Pellicer, entrepreneur individuel en France qui conçoit des applications et
des sites. Contact : <a href="mailto:contact@sillapps.com">contact@sillapps.com</a>. Les informations légales sont
dans les <a href="/be/fr/mentions-legales/">mentions légales</a> du site et sur
<a href="https://sillapps.com/legal.html">sillapps.com</a>.</p>
<p>Sillapps n'est pas un fournisseur d'énergie et n'a aucun lien avec un fournisseur, la bourse de l'électricité, la
Bundesnetzagentur ou le Fraunhofer ISE. Le site est financé par des annonces Google. Plus de détails dans la
<a href="/be/fr/confidentialite/">politique de confidentialité</a>.</p>
<h2>D'où viennent les prix ?</h2>
<p>Les prix proviennent de la Bundesnetzagentur | SMARD.de et sont récupérés par l'API ouverte d'Energy-Charts
(Fraunhofer ISE). Ce sont les résultats de l'enchère day-ahead européenne. Ils sont publiés sous licence
<a href="https://creativecommons.org/licenses/by/4.0/deed.fr">CC BY 4.0</a> : on peut les réutiliser en citant la
source.</p>
<p>Ce que fait ce site : il convertit les EUR/MWh en ct/kWh, calcule les moyennes par heure, par jour et par mois,
cherche les créneaux les moins chers et compare avec d'autres jours, d'autres mois et d'autres pays. Les prix par quart
d'heure de chaque mois sont téléchargeables en CSV, en bas de chaque page de mois, sous la même licence.</p>
<p>Un jour n'entre dans les calculs que si au moins 95 % de ses quarts d'heure sont connus. Sinon, la page du
mois le signale. Une page de mois n'apparaît qu'à partir de 7 jours complets.</p>
<h2>Quand le site est-il mis à jour ?</h2>
<p>Le site vérifie automatiquement plusieurs fois par jour s'il y a de nouveaux prix : toutes les demi-heures
entre 12:30 et 16:00 environ (une heure plus tard en été), car les prix du lendemain sont publiés vers 13:00, et vers
minuit pour passer au jour suivant. Les prix du lendemain sont en ligne le plus souvent avant 14:30. Chaque page du jour
indique quand les prix ont été récupérés pour la dernière fois.</p>
<h2>Une erreur ?</h2>
<p>Écrivez à <a href="mailto:contact@sillapps.com">contact@sillapps.com</a> avec l'adresse de la page, le jour et
l'heure, et ce qui ne va pas. Les prix peuvent être comparés avec
<a href="https://www.energy-charts.info/">energy-charts.info</a>. L'erreur sera vérifiée et corrigée. Si elle vient de
la source, la page du mois le signale.</p>
<p>Pour comprendre les prix eux-mêmes, voir le <a href="/be/fr/guide/">guide</a>.</p>""",
    },
    "de": {
        "title": "Über diese Seite | energie.sillapps.com",
        "desc": "Wer energie.sillapps.com betreibt, woher die Strompreise kommen, wann die Seite aktualisiert wird und wie "
                "du einen Fehler meldest.",
        "h1": "Über diese Seite",
        "crumb": "Über diese Seite",
        "body": """
<p class="lead">energie.sillapps.com zeigt den Day-Ahead-Strompreis für Deutschland (mit Luxemburg), Österreich, die
Niederlande und Belgien: pro Viertelstunde, Stunde, Tag und Monat. Die Seite ist kostenlos, unabhängig und nicht
offiziell.</p>
<h2>Wer steht dahinter?</h2>
<p>Sillapps, der Handelsname von Maxime Silla Pellicer, Einzelunternehmer in Frankreich, der Apps und Websites
entwickelt. Kontakt: <a href="mailto:contact@sillapps.com">contact@sillapps.com</a>. Die Pflichtangaben stehen im
<a href="/de/impressum/">Impressum</a> dieser Seite und auf <a href="https://sillapps.com/impressum.html">sillapps.com</a>.</p>
<p>Sillapps ist kein Stromanbieter und hat keine Verbindung zu einem Anbieter, zur Strombörse, zur Bundesnetzagentur oder
zum Fraunhofer ISE. Die Seite finanziert sich über Anzeigen von Google. Mehr dazu in der
<a href="/de/datenschutz/">Datenschutzerklärung</a>.</p>
<h2>Woher kommen die Preise?</h2>
<p>Die Preise stammen von der Bundesnetzagentur | SMARD.de und werden über die offene API von Energy-Charts (Fraunhofer
ISE) abgerufen. Es sind die Ergebnisse der europäischen Day-Ahead-Auktion. Sie stehen unter der Lizenz
<a href="https://creativecommons.org/licenses/by/4.0/deed.de">CC BY 4.0</a>: Du darfst sie mit Quellenangabe
weiterverwenden.</p>
<p>Was diese Seite damit macht: Sie rechnet EUR/MWh in ct/kWh um, bildet Mittelwerte pro Stunde, Tag und Monat, sucht die
günstigsten Blöcke und vergleicht mit anderen Tagen, Monaten und Ländern. Die Viertelstundenpreise jedes Monats gibt es
als CSV unten auf jeder Monatsseite, unter derselben Lizenz.</p>
<p>Ein Tag zählt nur, wenn mindestens 95 % seiner Viertelstunden bekannt sind. Fehlt mehr, steht das auf der
Monatsseite. Eine Monatsseite erscheint erst ab 7 vollständigen Tagen.</p>
<h2>Wann wird die Seite aktualisiert?</h2>
<p>Die Seite prüft mehrmals am Tag automatisch, ob es neue Preise gibt: jede halbe Stunde zwischen etwa 12:30 und
16:00 Uhr (im Sommer eine Stunde später), denn die Preise für morgen kommen gegen 13:00 Uhr, und gegen Mitternacht für
den Tageswechsel. Die Preise für morgen sind meist vor 14:30 Uhr online. Auf jeder Tagesseite steht, wann die Preise
zuletzt abgerufen wurden.</p>
<h2>Fehler gefunden?</h2>
<p>Schreib an <a href="mailto:contact@sillapps.com">contact@sillapps.com</a>: die Adresse der Seite, Tag und Uhrzeit und
was nicht stimmt. Die Preise kannst du mit <a href="https://www.energy-charts.info/">energy-charts.info</a> vergleichen.
Wir prüfen den Fehler und korrigieren ihn. Liegt er in der Quelle, steht das auf der Monatsseite.</p>
<p>Mehr über die Preise selbst steht im <a href="/de/ratgeber/">Ratgeber</a>.</p>""",
    },
}
