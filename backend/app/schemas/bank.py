from typing import Literal

# Thai banks and e-wallets that issue transfer slips. Stored as short codes.
type BankCode = Literal[
    "kbank",  # Kasikornbank (K PLUS)
    "scb",  # Siam Commercial Bank (SCB EASY)
    "bbl",  # Bangkok Bank
    "ktb",  # Krungthai (Krungthai NEXT)
    "bay",  # Krungsri
    "ttb",  # TMBThanachart
    "gsb",  # Government Savings Bank (MyMo)
    "baac",  # Bank for Agriculture and Agricultural Co-operatives
    "kkp",  # Kiatnakin Phatra
    "cimb",
    "uob",
    "lhbank",  # Land and Houses Bank
    "truemoney",
    "other",
]
