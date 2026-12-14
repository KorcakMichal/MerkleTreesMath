- Strom je graf, kde všechny mezi všemi vrcholy existuje cesta.
- Graf je složen ze stromů ne nutně propojených cestou.
- podstrom a podgraf jsou podmonožiny vrcholů a hran ze stromu, nebo grafu

mějme strom binární strom $$Q$$, který rozlišuje mezi pravým a levým dítětem, strom má hloubku $$D$$ a počet listů v hloubce $$D$$, $$I = 2^{D-1}$$, Q je strom když nepodvádím.

hloubka se indexuje od 1, ve stejné hloubce jsou vrcholy indexované od 0.

na jední hloubce a indexu, můžu mít víc vrcholů

## přiřazení hodnot vrcholům
vrcholu se dá přiřadit hodnota od 1 až do $$N = 2^{\lambda}$$

s tím, že hodnota je z ROM, $$h_{rodic} = f(i||d||h_1||h_2)$$, pokud toto platí tak vznikají mezi rodičem a dětma hrany

vezmu-li všechny spojené vrcholy, dostanu strom.

## otázka
jsem schopný v $$t$$ dotazech na ROM, postavit strom, kde v hloubce $$D$$ bude alespoň $$4I$$ vrcholů.