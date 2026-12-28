# Dependency graph

Panah solid adalah hard dependency dari `features.json`. Panah putus-putus adalah contract dependency yang hanya memblokir runtime integration. Provider dan consumer merujuk `FG-XX` pada registry. Node IDs di diagram menghilangkan tanda hubung untuk sintaks Mermaid.

```mermaid
flowchart TD
    FG04 --> FG03
    FG02 --> FG04
    FG17 --> FG05
    FG26 --> FG06
    FG18 --> FG07
    FG04 --> FG08
    FG07 --> FG09
    FG12 --> FG10
    FG13 --> FG10
    FG14 -. contract .-> FG10
    FG12 --> FG11
    FG04 --> FG12
    FG04 --> FG13
    FG13 --> FG14
    FG13 --> FG15
    FG04 --> FG16
    FG10 -. contract .-> FG17
    FG16 -. contract .-> FG17
    FG17 --> FG18
    FG18 --> FG19
    FG17 --> FG20
    FG04 --> FG21
    FG21 --> FG22
    FG34 --> FG22
    FG22 --> FG23
    FG23 --> FG24
    FG17 -. contract .-> FG24
    FG04 --> FG25
    FG04 --> FG26
    FG26 --> FG27
    FG26 --> FG28
    FG28 --> FG29
    FG24 --> FG30
    FG36 --> FG31
    FG13 --> FG32
    FG04 --> FG33
    FG33 --> FG34
    FG04 --> FG35
    FG04 --> FG36
    FG04 --> FG37
    FG36 --> FG38
    FG38 --> FG39
```

Siklus hard dependency ditolak oleh `TopologicalSorter` di registry validator. Feedback loop seperti outcome→learning→future recommendations adalah alur runtime; jangan tambahkan arah balik sebagai implementation dependency.

[Matriks dengan alasan dan fallback](FEATURE-DEPENDENCY-MATRIX.md) · [critical path](CRITICAL-PATH.md)
