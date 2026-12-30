"""Breeding query engine for 1-generation and 2-generation paths."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

from .formula import is_breeding_parent_suspended


class BreedingCalculator:
    def __init__(self, pals: Sequence[Dict[str, Any]], relations: Sequence[Dict[str, str]]) -> None:
        self.pals = list(pals)
        self.relations = list(relations)
        self.index_by_id = {str(pal["id"]): i for i, pal in enumerate(self.pals)}
        self.special = {i for i, pal in enumerate(self.pals) if pal.get("sourceOnly")}
        self.suspended = {i for i, pal in enumerate(self.pals) if is_breeding_parent_suspended(pal.get("id"))}

    def get_pal_index(self, pal_id: Optional[str]) -> Optional[int]:
        if not pal_id:
            return None
        return self.index_by_id.get(str(pal_id).lower())

    def _skip(self, a: int, b: int, child: int, include_special: bool) -> bool:
        ids = (a, b, child)
        if any(i in self.suspended for i in ids):
            return True
        if not include_special and any(i in self.special for i in ids):
            return True
        return False

    def query(
        self,
        *,
        generation: int = 1,
        parent_a: Optional[str] = None,
        parent_b: Optional[str] = None,
        target: Optional[str] = None,
        include_special: bool = False,
        page: int = 1,
        page_size: int = 24,
    ) -> Dict[str, Any]:
        page = page if page > 0 else 1
        page_size = page_size if page_size > 0 else 24
        parent_a_index = self.get_pal_index(parent_a)
        parent_b_index = self.get_pal_index(parent_b)
        target_index = self.get_pal_index(target)
        if generation <= 1:
            matches = self._query_first(parent_a_index, parent_b_index, target_index, include_special)
        else:
            matches = self._query_second(parent_a_index, target_index, include_special)
        total = len(matches)
        total_pages = max(1, (total + page_size - 1) // page_size)
        page = min(page, total_pages)
        start = (page - 1) * page_size
        return {
            "records": matches[start : start + page_size],
            "total": total,
            "page": page,
            "pageSize": page_size,
            "totalPages": total_pages,
        }

    def _query_first(
        self,
        selected_a: Optional[int],
        selected_b: Optional[int],
        target: Optional[int],
        include_special: bool,
    ) -> List[Dict[str, Any]]:
        matches: List[Dict[str, Any]] = []
        for rel in self.relations:
            a = self.get_pal_index(rel["parentA"])
            b = self.get_pal_index(rel["parentB"])
            child = self.get_pal_index(rel["child"])
            if a is None or b is None or child is None:
                continue
            if self._skip(a, b, child, include_special):
                continue
            if target is not None and child != target:
                continue
            if selected_a is not None and selected_b is not None:
                pair_ok = (a == selected_a and b == selected_b) or (a == selected_b and b == selected_a)
                if not pair_ok:
                    continue
            else:
                selected = selected_a if selected_a is not None else selected_b
                if selected is not None and a != selected and b != selected:
                    continue
            anchor = selected_a if selected_a is not None else selected_b
            if anchor is not None and b == anchor and a != anchor:
                a, b = b, a
            matches.append(
                {
                    "steps": [
                        {
                            "parentA": self.pals[a]["id"],
                            "parentB": self.pals[b]["id"],
                            "child": self.pals[child]["id"],
                        }
                    ]
                }
            )
        return matches

    def _query_second(
        self,
        start: Optional[int],
        target: Optional[int],
        include_special: bool,
    ) -> List[Dict[str, Any]]:
        if start is None or target is None:
            return []
        by_parent: Dict[int, List[tuple[int, int, int]]] = {i: [] for i in range(len(self.pals))}
        for rel in self.relations:
            a = self.get_pal_index(rel["parentA"])
            b = self.get_pal_index(rel["parentB"])
            child = self.get_pal_index(rel["child"])
            if a is None or b is None or child is None:
                continue
            if self._skip(a, b, child, include_special):
                continue
            by_parent[a].append((a, b, child))
            if a != b:
                by_parent[b].append((b, a, child))
        matches: List[Dict[str, Any]] = []
        for first in by_parent.get(start, []):
            mid = first[2]
            for second in by_parent.get(mid, []):
                if second[2] != target:
                    continue
                matches.append(
                    {
                        "steps": [
                            {
                                "parentA": self.pals[first[0]]["id"],
                                "parentB": self.pals[first[1]]["id"],
                                "child": self.pals[first[2]]["id"],
                            },
                            {
                                "parentA": self.pals[second[0]]["id"],
                                "parentB": self.pals[second[1]]["id"],
                                "child": self.pals[second[2]]["id"],
                            },
                        ]
                    }
                )
        return matches
