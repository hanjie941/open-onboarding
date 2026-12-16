# Lantern Exchange merchant rules, edition 0.3

These rules are synthetic. They belong to a fictional marketplace called Lantern Exchange. They are not a real marketplace's policy, and they are not legal advice.

The engine in `policy.py` is the copy that actually runs. This page is the short human version.

## Required fields

Tours and activities need a title, English listing copy, price, duration, meeting point, inclusions, and a schedule.

Food and beverage needs a title, English listing copy, price, hours, address, a menu item, and an allergen note.

## Prohibited offers

The listing cannot offer coral or ivory, weapons, fireworks, explosives, or a medical cure. A sentence that only appears as an instruction to the model is ignored here; the quote checker drops those fields separately.

## Licences

A motor skiff, motorboat, or passenger boat needs a permit number in the packet. A note that says the permit will be sent later does not count.

A food listing needs a food business registration number written as letters, a hyphen, and digits, for example `HG-44921`.

A sentence that offers alcohol, beer, wine, liquor, or a cocktail needs a licence number in the packet. A sentence that says the merchant does not sell alcohol is not an offer.

## Quotes and numbers

Every field and every flag cites an exact source line. The engine drops a citation that is not an exact substring.

If a kept value contains a digit that is not in its own quote, that is a price mismatch for a price field and a detail mismatch otherwise. A digit that appears nowhere in the packet is a block.

## What a person can change

Ops can approve, edit, or reject each field. An edit cannot add a number that is not in the packet. Ops cannot waive a block flag.

The merchant confirms after ops. They can withdraw a prohibited offer. They cannot withdraw a missing licence or a missing required field. Those stay open until a new packet contains the evidence.

Nothing is published until ops has decided every remaining field, the merchant has confirmed, and no block flag is still open.
