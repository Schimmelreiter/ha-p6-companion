"""One-time takeover of an installation of a predecessor integration with the same data layout.

When set up, the config flow offers the existing config entries of other integrations that store their data
the same way. The new entry gets the old options and searches and data {"uebernahme": <old entry id>}.
Before anything else is loaded, async_takeover moves everything over:
  - the stored data (models, searches, visits), with the search ids of the new entry
  - the folder <config>/<old domain> -> <config>/p6_companion (existing files are kept)
  - devices and entities to the new entry; entity ids stay, except those containing the old domain, which get
    the new domain (Home Assistant carries their history along), restored states included
  - the old entry is removed at the end.
"""

from __future__ import annotations

import inspect
import logging
import shutil
from pathlib import Path
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er, restore_state
from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .mapping import FILES as MAPPING_FILES

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

_LOGGER = logging.getLogger(__name__)

KEY = "uebernahme"


async def takeover_candidates(hass: HomeAssistant) -> dict[str, str]:
    """Config entries of other integrations whose stored data has the same layout."""
    out = {}
    for entry in hass.config_entries.async_entries():
        if entry.domain == DOMAIN:
            continue
        try:
            data = await Store(hass, 1, f"{entry.domain}.{entry.entry_id}").async_load()
        except Exception:  # noqa: BLE001 - other formats, other versions: not a candidate
            continue
        if isinstance(data, dict) and {"models", "index", "next_uid"} <= data.keys():
            out[entry.entry_id] = f"{entry.title} ({entry.domain})"
    return out


def subentry_map(old: ConfigEntry, new: ConfigEntry) -> dict[str, str]:
    """Old search id -> new search id (same type, title and data, in order)."""
    free = list(new.subentries.values())
    out: dict[str, str] = {}
    for sid, sub in old.subentries.items():
        for cand in free:
            if (cand.subentry_type, cand.title, dict(cand.data)) == (sub.subentry_type, sub.title, dict(sub.data)):
                out[sid] = cand.subentry_id
                free.remove(cand)
                break
    return out


def remap_db(db: dict[str, Any], subs: dict[str, str]) -> dict[str, Any]:
    """Search ids in the stored data: db["searches"] and every model's "searches"."""
    db = dict(db)
    db["searches"] = {subs.get(k, k): v for k, v in (db.get("searches") or {}).items()}
    for rec in (db.get("models") or {}).values():
        if isinstance(rec.get("searches"), dict):
            rec["searches"] = {subs.get(k, k): v for k, v in rec["searches"].items()}
    return db


def new_unique_id(uid: str, old_id: str, new_id: str, subs: dict[str, str]) -> str:
    if uid.startswith(f"{old_id}_"):
        return f"{new_id}_{uid[len(old_id) + 1:]}"
    for old_sid, new_sid in subs.items():
        if uid.startswith(f"{old_sid}_"):
            return f"{new_sid}_{uid[len(old_sid) + 1:]}"
    return uid


def new_identifier(ident: str, old_id: str, new_id: str, subs: dict[str, str]) -> str:
    if ident == old_id or ident.startswith(f"{old_id}_"):
        return new_id + ident[len(old_id):]
    return subs.get(ident, ident)


def _copy_folder(src: Path, dst: Path) -> int:
    """Copy files that do not exist in dst yet; returns their number.

    The predecessor kept copies of the bundled mapping files there: they are left behind (the bundled ones apply,
    own versions are put into the new folder beforehand), as are its backup copies.
    """
    if not src.is_dir():
        return 0
    n = 0
    for path in src.rglob("*"):
        if path.is_dir():
            continue
        if path.parent == src and (path.name in MAPPING_FILES or ".bak" in path.suffixes or path.suffix == ".sik"):
            continue
        target = dst / path.relative_to(src)
        if target.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        n += 1
    return n


async def async_takeover(hass: HomeAssistant, entry: ConfigEntry) -> None:
    old_id = entry.data.get(KEY)
    if not old_id:
        return
    old = hass.config_entries.async_get_entry(old_id)
    if old is None or old.domain == DOMAIN:
        _LOGGER.warning("Übernahme: alter Eintrag %s nicht gefunden", old_id)
        hass.config_entries.async_update_entry(entry, data={k: v for k, v in entry.data.items() if k != KEY})
        return
    old_domain = old.domain
    if old.state is ConfigEntryState.LOADED:
        await hass.config_entries.async_unload(old_id)
    subs = subentry_map(old, entry)

    # data
    old_store: Store[dict[str, Any]] = Store(hass, 1, f"{old_domain}.{old_id}")
    db = await old_store.async_load()
    if db:
        await Store(hass, 1, f"{DOMAIN}.{entry.entry_id}").async_save(remap_db(db, subs))
    copied = await hass.async_add_executor_job(
        _copy_folder, Path(hass.config.path(old_domain)), Path(hass.config.path(DOMAIN)))

    # entities first: moving or leaving a device would take entities still linked to the old entry along
    ent_reg = er.async_get(hass)
    rs = restore_state.async_get(hass)
    restored = getattr(rs, "last_states", None)  # older Home Assistant: by entity id (newer: by registry id)
    moved = renamed = 0
    for ent in er.async_entries_for_config_entry(ent_reg, old_id):
        ent_reg.async_update_entity_platform(
            ent.entity_id, DOMAIN, new_config_entry_id=entry.entry_id,
            new_config_subentry_id=subs.get(ent.config_subentry_id) if ent.config_subentry_id else None,
            new_unique_id=new_unique_id(ent.unique_id, old_id, entry.entry_id, subs))
        moved += 1
        if old_domain in ent.entity_id:
            new_eid = ent.entity_id.replace(old_domain, DOMAIN)
            if ent_reg.async_get(new_eid) is None:
                ent_reg.async_update_entity(ent.entity_id, new_entity_id=new_eid)
                if isinstance(restored, dict) and ent.entity_id in restored:
                    restored[new_eid] = restored[ent.entity_id]
                renamed += 1

    # devices: identifiers of the new domain, then over to the new entry
    dev_reg = dr.async_get(hass)
    single = "new_config_entry_id" in inspect.signature(dev_reg.async_update_device).parameters
    for dev in dr.async_entries_for_config_entry(dev_reg, old_id):
        idents = {(DOMAIN if d == old_domain else d, new_identifier(i, old_id, entry.entry_id, subs) if d == old_domain else i)
                  for d, i in dev.identifiers}
        if single:
            old_sub = getattr(dev, "config_subentry_id", None)
            dev_reg.async_update_device(dev.id, new_identifiers=idents, new_config_entry_id=entry.entry_id,
                                        new_config_subentry_id=subs.get(old_sub) if old_sub else None)
        else:
            old_subs = dev.config_entries_subentries.get(old_id) or {None}
            new_sub = next((subs[s] for s in old_subs if s in subs), None)
            dev_reg.async_update_device(dev.id, new_identifiers=idents, add_config_entry_id=entry.entry_id,
                                        add_config_subentry_id=new_sub)
            dev_reg.async_update_device(dev.id, remove_config_entry_id=old_id)

    hass.config_entries.async_update_entry(entry, data={k: v for k, v in entry.data.items() if k != KEY})
    await hass.config_entries.async_remove(old_id)
    _LOGGER.warning("Übernahme aus %s: %s Entitäten (%s umbenannt), %s Dateien, %s Suchen",
                    old_domain, moved, renamed, copied, len(subs))
