"""Optically group functional operators using each face's own symbols."""

SEQUENCES = """$> *> +> <$ <$> <* <*> <+ <+> <> <<< >>> <|> <|| <|||
||> |||> ||| :< :<: :> :>: <: <:< <:> >: >:< >:>""".split()


def draw(text, width, axis, place):
    # Bring the tips closer together for nested chevrons. Narrow marks
    # reserve less space than the centered math and currency symbols.
    spacing = {"|": .43, ":": .53, "$": .96, "+": .95, "*": .88}
    advance = .62 if text in ("<<<", ">>>") else .83
    spans = [width * spacing.get(char, advance) for char in text]
    x = (len(text) * width - sum(spans)) / 2
    for char, span in zip(text, spans):
        max_width = width * .74 if char in "<>" else span * .85
        max_height = width * (.84 if char == ":" else 1.12)
        place(char, x + span / 2, axis, max_width, max_height)
        x += span
