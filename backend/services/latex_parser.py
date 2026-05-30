"""
LaTeX parser for extracting cryptographic scheme phases.

Parses LaTeX source code to identify phases like:
  \textbf{(1) Global Setup.}
  \textbf{(2) Authority Setup.}
  \textbf{(4) Key Generation.}

Also extracts formulas within each phase.
"""

import re
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ExtractedPhase:
    number: Optional[int] = None
    name: str = ""
    content: str = ""
    formulas: list[str] = field(default_factory=list)


@dataclass
class ParseResult:
    title: Optional[str] = None
    phases: list[ExtractedPhase] = field(default_factory=list)
    raw_latex: str = ""


# Pattern 1: \textbf{(N) PhaseName.} or \textbf{(N) PhaseName}
PHASE_NUMBERED = re.compile(
    r'\\textbf\s*\{\s*\(?(\d+)\)?\s*[:.\-]?\s*([^}]*?)\s*\.?\s*\}'
)

# Pattern 2: \textbf{PhaseName} (no number, starts with uppercase)
PHASE_UNNUMBERED = re.compile(
    r'\\textbf\s*\{\s*([A-Z][^}]{2,}?)\s*\.?\s*\}'
)

# Section headers for context
SUBSECTION = re.compile(r'\\(?:sub)*section\s*\{([^}]+)\}')

# Formula patterns
FORMULA_PATTERNS = [
    re.compile(r'\$\$(.+?)\$\$', re.DOTALL),                    # $$...$$
    re.compile(r'\\\[(.+?)\\\]', re.DOTALL),                    # \[...\]
    re.compile(r'\\begin\s*\{((?:align|equation|gather|multline)\*?)\}\s*(.+?)\\end\s*\{\1\}', re.DOTALL),
    re.compile(r'(?<!\$)\$(?!\$)(.+?)(?<!\$)\$(?!\$)'),          # $...$
]


def _extract_formulas(text: str) -> list[str]:
    """Extract all mathematical formulas from LaTeX text."""
    formulas = []
    for pattern in FORMULA_PATTERNS:
        for match in pattern.finditer(text):
            content = match.group(match.lastindex or 1).strip()
            if content and len(content) > 1:
                formulas.append(content)
    return formulas


def _find_phase_boundaries(latex: str) -> list[tuple[int, Optional[int], str, int]]:
    """
    Find all phase delimiters in the LaTeX text.
    Returns list of (match_start, phase_number, phase_name, end_of_header).
    """
    boundaries = []

    # First pass: find all \textbf{...} and check if they are phase headers
    for match in re.finditer(r'\\textbf\s*\{([^}]*)\}', latex):
        inner = match.group(1).strip()
        start = match.start()
        end = match.end()

        # Try numbered pattern: (N) Name
        num_match = re.match(r'\(?(\d+)\)?\s*[:.\-]?\s*(.*?)\.?\s*$', inner)
        if num_match:
            number = int(num_match.group(1))
            name = num_match.group(2).strip()
            if name:
                boundaries.append((start, number, name, end))
                continue

        # Try unnumbered: starts with uppercase, is a phase-like name
        if re.match(r'^[A-Z][a-zA-Z\s]{2,}', inner) and not re.match(r'^(The|A|An|In|For|Let|If|We|It)\b', inner):
            name = inner.rstrip('.')
            boundaries.append((start, None, name, end))

    # Sort by position
    boundaries.sort(key=lambda x: x[0])
    return boundaries


def _find_section_title(latex: str) -> Optional[str]:
    """Extract the first \\subsection or \\subsubsection title."""
    match = SUBSECTION.search(latex)
    if match:
        return match.group(1).strip()
    return None


def parse_latex(latex: str) -> ParseResult:
    """
    Parse LaTeX source code to extract cryptographic scheme phases.

    Identifies phases by:
    1. \textbf{(N) PhaseName.} - numbered bold phases (primary)
    2. \textbf{PhaseName} - unnumbered bold phases (fallback)
    3. Entire input as single phase (final fallback)

    Returns ParseResult with extracted phases, each containing
    their content and formulas.
    """
    if not latex or not latex.strip():
        return ParseResult(raw_latex=latex)

    title = _find_section_title(latex)
    boundaries = _find_phase_boundaries(latex)

    if not boundaries:
        # Fallback: treat entire input as one phase
        formulas = _extract_formulas(latex)
        return ParseResult(
            title=title,
            phases=[ExtractedPhase(
                number=1,
                name="Full Protocol",
                content=latex.strip(),
                formulas=formulas,
            )],
            raw_latex=latex,
        )

    phases = []
    for i, (start, number, name, header_end) in enumerate(boundaries):
        # Content is from end of this header to start of next header (or end of text)
        if i + 1 < len(boundaries):
            content_end = boundaries[i + 1][0]
        else:
            content_end = len(latex)

        content = latex[header_end:content_end].strip()
        # Remove leading whitespace/newlines
        content = re.sub(r'^\s*\n', '', content)

        formulas = _extract_formulas(content)

        phases.append(ExtractedPhase(
            number=number,
            name=name,
            content=content,
            formulas=formulas,
        ))

    return ParseResult(
        title=title,
        phases=phases,
        raw_latex=latex,
    )


# Quick test
if __name__ == "__main__":
    sample = r"""
\subsection{Concrete Construction}
\textbf{(1) Global Setup.}
Given a security parameter $\kappa$ and the maximum supported width of LSSS access matrices
$w_{\max}=w_{\max}(\kappa)$, the global setup algorithm first defines the attribute universe
$\mathcal{AU}$. It then runs a bilinear group generator $\mathcal{G}(\kappa)$ to obtain a bilinear group of prime order $q$,
$\mathbb{G}=\langle q, G, G_T, g, e\rangle$,
where $g$ is a generator of $G$.

\textbf{(2) Authority Setup.}
Given the global parameters $\mathsf{\text{GP}}$ and an attribute $u\in\mathcal{AU}$ managed by an authority,
the authority randomly selects
$\alpha_u, y_{u,2},\ldots,y_{u,w_{\max}} \leftarrow \mathbb{Z}_q$.

\textbf{(4) Key Generation.}
The key generation algorithm takes as input the global parameters.
\[
\mathsf{sk}_{\text{GID},u} = g^{\alpha_u} \cdot \prod_{j=2}^{w_{\max}} \mathcal{H}(\text{GID}\parallel j)^{y_{u,j}}
\]

\textbf{(5) Offline Encryption.}
The offline encryption algorithm depends only on the public parameters.

\textbf{(6) Online Encryption.}
The online encryption algorithm takes as input the global parameters.

\textbf{(7) Decryption.}
The decryption algorithm takes as input the global parameters.
"""
    result = parse_latex(sample)
    print(f"Title: {result.title}")
    print(f"Phases found: {len(result.phases)}")
    for p in result.phases:
        print(f"  ({p.number}) {p.name} — {len(p.formulas)} formulas, {len(p.content)} chars")
