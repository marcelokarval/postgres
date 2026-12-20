"""Versioned synthetic fixture catalogue, independent of HTTP and persistence."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class FixtureModel(BaseModel):
    model_config = ConfigDict(extra='forbid')


class FixtureItem(FixtureModel):
    id: str
    workspace: Literal['workspace-a', 'workspace-b']
    name: str = Field(min_length=1, max_length=100)
    state: Literal['active', 'inactive', 'deleted'] = 'active'
    grants: list[Literal['workspace-a', 'workspace-b']] = []
    relation: str | None = None


class Component(FixtureModel):
    items: list[FixtureItem] = []


class Expectation(FixtureModel):
    status: int = Field(ge=100, le=599)
    code: str | None = None


class Scenario(FixtureModel):
    id: str
    contract: Literal['v1']
    operation: Literal['createItem', 'listItems', 'getItem', 'getOperation', 'relation', 'restore']
    profile: str
    volume: int = Field(ge=0)
    seed: int
    clock: datetime
    principal: Literal['mock-a', 'mock-b']
    scope: Literal['workspace-a', 'workspace-b']
    components: list[str]
    preconditions: list[str]
    expect: Expectation


class Catalogue(FixtureModel):
    version: Literal[1]
    components: dict[str, Component]
    scenarios: list[Scenario]

    @model_validator(mode='after')
    def references_are_consistent(self):
        seen = set()
        for scenario in self.scenarios:
            if scenario.id in seen:
                raise ValueError(f'{scenario.id}: duplicate scenario')
            seen.add(scenario.id)
            if scenario.scope != {'mock-a': 'workspace-a', 'mock-b': 'workspace-b'}[scenario.principal]:
                raise ValueError(f'{scenario.id}: principal/scope mismatch')
            items = []
            for component in scenario.components:
                if component not in self.components:
                    raise ValueError(f'{scenario.id}: unknown component {component}')
                items.extend(self.components[component].items)
            ids = [item.id for item in items]
            if len(ids) != len(set(ids)):
                raise ValueError(f'{scenario.id}: duplicate item')
            if scenario.volume != len(items):
                raise ValueError(f'{scenario.id}: inconsistent volume')
            for item in items:
                if item.relation and item.relation not in ids:
                    raise ValueError(f'{scenario.id}: {item.id}.relation missing')
        return self

    def scenario(self, name: str) -> Scenario:
        for scenario in self.scenarios:
            if scenario.id == name:
                return scenario
        raise ValueError(f'unknown scenario: {name}')


def load_catalogue() -> Catalogue:
    return Catalogue.model_validate_json((Path(__file__).parent / 'fixtures.json').read_text(encoding='utf-8'))


def install_scenario(store, scenario_id: str):
    """Install a validated scenario into one in-process mock session."""
    from app import Item, ref
    catalog = load_catalogue()
    scenario = catalog.scenario(scenario_id)
    store.reset()
    store.items.clear()
    ids = {}
    for component_name in scenario.components:
        for item in catalog.components[component_name].items:
            public_ref = ref('itm', f'catalog:{scenario.seed}:{item.id}')
            ids[item.id] = public_ref
            model = Item(public_ref=public_ref, name=item.name, metadata=None, created_at=scenario.clock)
            # Validate both the fixture and the serialized API representation.
            model = Item.model_validate_json(model.model_dump_json())
            store.items[public_ref] = (item.workspace, model)
            store.lifecycle[public_ref] = item.state
            store.grants[public_ref] = set(item.grants)
    for component_name in scenario.components:
        for item in catalog.components[component_name].items:
            if item.relation:
                store.relations[ids[item.id]] = ids[item.relation]
    return scenario, ids
