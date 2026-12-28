-- Isolated candidate derived from LFG 0007; not part of an installed manifest.
create or replace function prop4you_leadfinder_group.upsert_system_area_projection(
  p_slug_id text,
  p_area_type text,
  p_name text,
  p_state_code text default null,
  p_provider_slug text default 'realtor',
  p_provider_geo_id text default null,
  p_provider_area_ref text default null,
  p_realty_id text default null,
  p_provider_area_type text default null,
  p_center_lng double precision default null,
  p_center_lat double precision default null,
  p_bbox_west double precision default null,
  p_bbox_south double precision default null,
  p_bbox_east double precision default null,
  p_bbox_north double precision default null,
  p_registration_status text default 'projected',
  p_boundary_status text default 'unknown',
  p_lineage jsonb default '{}'::jsonb,
  p_metadata jsonb default '{}'::jsonb
)
returns prop4you_leadfinder_group.system_areas
language plpgsql
as $$
declare
  v_area prop4you_leadfinder_group.system_areas%rowtype;
  v_centroid geometry(Point, 4326);
  v_bbox geometry(Polygon, 4326);
begin
  if base.clean_text(p_slug_id) is null or base.clean_text(p_area_type) is null or base.clean_text(p_name) is null then
    raise exception 'p_slug_id, p_area_type, and p_name are required';
  end if;
  if p_center_lng is not null or p_center_lat is not null then
    if p_center_lng is null or p_center_lat is null or p_center_lng < -180 or p_center_lng > 180 or p_center_lat < -90 or p_center_lat > 90 then
      raise exception 'invalid centroid coordinates';
    end if;
    v_centroid := ST_SetSRID(ST_MakePoint(p_center_lng, p_center_lat), 4326)::geometry(Point, 4326);
  end if;
  if p_bbox_west is not null or p_bbox_south is not null or p_bbox_east is not null or p_bbox_north is not null then
    if p_bbox_west is null or p_bbox_south is null or p_bbox_east is null or p_bbox_north is null then
      raise exception 'bbox requires west/south/east/north';
    end if;
    -- NaN and infinities fail these closed ranges in PostgreSQL as well.
    if not (p_bbox_west between -180 and 180 and p_bbox_east between -180 and 180
            and p_bbox_south between -90 and 90 and p_bbox_north between -90 and 90) then
      raise exception 'invalid bbox coordinates';
    end if;
    v_bbox := ST_MakeEnvelope(p_bbox_west, p_bbox_south, p_bbox_east, p_bbox_north, 4326)::geometry(Polygon, 4326);
  end if;

  insert into prop4you_leadfinder_group.system_areas (
    slug_id, area_type, name, state_code, provider_slug, provider_geo_id, provider_area_ref, realty_id, provider_area_type,
    centroid, bbox, boundary_status, viewport_status, registration_status, search_label, lineage, metadata
  ) values (
    base.clean_text(p_slug_id), base.clean_text(p_area_type), base.clean_text(p_name), upper(nullif(base.clean_text(p_state_code), '')),
    coalesce(base.clean_text(p_provider_slug), 'realtor'), base.clean_text(p_provider_geo_id), base.clean_text(p_provider_area_ref), base.clean_text(p_realty_id), base.clean_text(p_provider_area_type),
    v_centroid, v_bbox, coalesce(base.clean_text(p_boundary_status), 'unknown'), case when v_bbox is not null or v_centroid is not null then 'derived' else 'unknown' end,
    coalesce(base.clean_text(p_registration_status), 'projected'), base.clean_text(p_name), coalesce(p_lineage, '{}'::jsonb), coalesce(p_metadata, '{}'::jsonb)
  )
  on conflict (slug_id, area_type, state_code, country_code) do update set
    name = excluded.name,
    provider_slug = excluded.provider_slug,
    provider_geo_id = coalesce(prop4you_leadfinder_group.system_areas.provider_geo_id, excluded.provider_geo_id),
    provider_area_ref = coalesce(prop4you_leadfinder_group.system_areas.provider_area_ref, excluded.provider_area_ref),
    realty_id = coalesce(prop4you_leadfinder_group.system_areas.realty_id, excluded.realty_id),
    provider_area_type = coalesce(prop4you_leadfinder_group.system_areas.provider_area_type, excluded.provider_area_type),
    centroid = coalesce(prop4you_leadfinder_group.system_areas.centroid, excluded.centroid),
    bbox = coalesce(prop4you_leadfinder_group.system_areas.bbox, excluded.bbox),
    boundary_status = case when prop4you_leadfinder_group.system_areas.boundary_status = 'unknown' then excluded.boundary_status else prop4you_leadfinder_group.system_areas.boundary_status end,
    viewport_status = case when prop4you_leadfinder_group.system_areas.viewport_status = 'unknown' then excluded.viewport_status else prop4you_leadfinder_group.system_areas.viewport_status end,
    registration_status = excluded.registration_status,
    lineage = prop4you_leadfinder_group.system_areas.lineage || excluded.lineage,
    metadata = prop4you_leadfinder_group.system_areas.metadata || excluded.metadata
  returning * into v_area;

  insert into prop4you_leadfinder_group.system_area_provider_identities (
    system_area_id, provider_slug, provider_area_ref, provider_geo_id, provider_slug_id, provider_area_type, identity_status, lineage
  ) values (
    v_area.id, v_area.provider_slug, v_area.provider_area_ref, v_area.provider_geo_id, v_area.slug_id, v_area.provider_area_type, 'active', coalesce(p_lineage, '{}'::jsonb)
  )
  on conflict do nothing;

  insert into prop4you_leadfinder_group.system_area_aliases (system_area_id, alias, alias_kind, search_terms)
  values (v_area.id, v_area.search_label, 'display', base.normalize_search_terms(v_area.search_label))
  on conflict (system_area_id, alias_kind, alias) do nothing;

  return v_area;
end;
$$;
