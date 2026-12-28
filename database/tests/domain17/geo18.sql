\set ON_ERROR_STOP on
\echo 'DOM-D: real PostGIS SystemArea projection'
\ir ../../ddl/projects/prop4you/leadfinder_group/0007_systemarea_autocomplete_geography_projection.sql
do $$ declare a prop4you_leadfinder_group.system_areas; b prop4you_leadfinder_group.system_areas; n int; begin
 a := prop4you_leadfinder_group.upsert_system_area_projection('geo-lab','city','Geo Lab','CA',p_provider_geo_id=>'geo-id',p_center_lng=>-122,p_center_lat=>37,p_bbox_west=>-123,p_bbox_south=>36,p_bbox_east=>-121,p_bbox_north=>38,p_lineage=>'{"source":"synthetic"}');
 b := prop4you_leadfinder_group.upsert_system_area_projection('geo-lab','city','Geo Lab','CA',p_provider_geo_id=>'geo-id',p_center_lng=>-120,p_center_lat=>39);
 if a.id is distinct from b.id or st_srid(b.centroid) is distinct from 4326 or st_srid(b.bbox) is distinct from 4326 or st_x(b.centroid) is distinct from -122 or st_y(b.centroid) is distinct from 37 then raise exception 'spatial identity, SRID or first valid geometry'; end if;
 select count(*) into strict n from prop4you_leadfinder_group.system_area_aliases where system_area_id=a.id;
 if n is distinct from 1 then raise exception 'duplicate alias'; end if;
 select count(*) into strict n from prop4you_leadfinder_group.system_area_provider_identities where system_area_id=a.id;
 if n is distinct from 1 then raise exception 'duplicate provider identity'; end if;
 if not exists (select 1 from prop4you_leadfinder_group.search_system_area_autocomplete('Geo Lab',array['city'],'CA',1) where value=a.public_ref and center='[-122,37]'::jsonb and bbox='[-123,36,-121,38]'::jsonb) then raise exception 'autocomplete'; end if;
 begin perform prop4you_leadfinder_group.upsert_system_area_projection('geo-lab','city','Geo Lab','CA',p_center_lng=>181,p_center_lat=>37); raise exception 'invalid centroid accepted'; exception when raise_exception then if sqlerrm is distinct from 'invalid centroid coordinates' then raise; end if; end;
 if not exists(select 1 from prop4you_leadfinder_group.system_areas where id=a.id and st_x(centroid)=-122 and lineage->>'source'='synthetic') then raise exception 'invalid update changed prior value'; end if;
 begin update prop4you_leadfinder_group.system_areas set centroid=st_setsrid(st_makepoint(0,0),3857) where id=a.id; raise exception 'wrong SRID accepted'; exception when invalid_parameter_value then null; end;
 -- The current function checks centroid bounds, but does not check bbox bounds.
 b := prop4you_leadfinder_group.upsert_system_area_projection('geo-bbox-lab','city','BBox Lab','CA',p_bbox_west=>181,p_bbox_south=>36,p_bbox_east=>182,p_bbox_north=>38);
 if st_xmin(b.bbox) is distinct from 181 then raise exception 'bbox bounds observation changed'; end if;
end $$;
\echo 'OBSERVED SystemArea accepts bbox longitude outside [-180,180]'
-- Snapshot all rows, including the historical invalid bbox, before replacing the function.
create temporary table geo_before_areas as select * from prop4you_leadfinder_group.system_areas;
create temporary table geo_before_aliases as select * from prop4you_leadfinder_group.system_area_aliases;
create temporary table geo_before_identities as select * from prop4you_leadfinder_group.system_area_provider_identities;
-- Apply the candidate twice after preserving the historical observation above.
\ir ../../candidates/projections/0009_system_area_bounds.sql
\ir ../../candidates/projections/0009_system_area_bounds.sql
do $$
declare
  before_row jsonb;
  after_row jsonb;
  before_aliases bigint;
  before_identities bigint;
  before_areas bigint;
  bounds double precision[];
  area prop4you_leadfinder_group.system_areas;
begin
  if exists ((select * from geo_before_areas except all select * from prop4you_leadfinder_group.system_areas)
             union all (select * from prop4you_leadfinder_group.system_areas except all select * from geo_before_areas))
     or exists ((select * from geo_before_aliases except all select * from prop4you_leadfinder_group.system_area_aliases)
             union all (select * from prop4you_leadfinder_group.system_area_aliases except all select * from geo_before_aliases))
     or exists ((select * from geo_before_identities except all select * from prop4you_leadfinder_group.system_area_provider_identities)
             union all (select * from prop4you_leadfinder_group.system_area_provider_identities except all select * from geo_before_identities)) then
    raise exception 'candidate installation changed data';
  end if;
  select to_jsonb(a) into strict before_row from prop4you_leadfinder_group.system_areas a where slug_id='geo-lab';
  select count(*) into strict before_aliases from prop4you_leadfinder_group.system_area_aliases;
  select count(*) into strict before_identities from prop4you_leadfinder_group.system_area_provider_identities;
  select count(*) into strict before_areas from prop4you_leadfinder_group.system_areas;
  foreach bounds slice 1 in array array[
    array[-181, -20, 10, 20]::double precision[], array[-10, -20, 181, 20]::double precision[],
    array[181, -20, 10, 20]::double precision[], array[-10, -20, -181, 20]::double precision[],
    array[-10, -91, 10, 20]::double precision[], array[-10, -20, 10, 91]::double precision[],
    array[-10, 91, 10, 20]::double precision[], array[-10, -20, 10, -91]::double precision[],
    array['NaN'::double precision, -20, 10, 20], array[-10, -20, 'Infinity'::double precision, 20],
    array[-10, '-Infinity'::double precision, 10, 20]
  ] loop
    begin
      perform prop4you_leadfinder_group.upsert_system_area_projection('geo-lab','city','Changed','CA',p_provider_geo_id=>'new-id',p_bbox_west=>bounds[1],p_bbox_south=>bounds[2],p_bbox_east=>bounds[3],p_bbox_north=>bounds[4],p_lineage=>'{"changed":true}');
      raise exception 'invalid bbox accepted';
    exception when raise_exception then
      if sqlerrm is distinct from 'invalid bbox coordinates' then raise; end if;
    end;
  end loop;
  begin
    perform prop4you_leadfinder_group.upsert_system_area_projection('geo-partial','city','Partial','CA',p_bbox_west=>0);
    raise exception 'partial bbox accepted';
  exception when raise_exception then
    if sqlerrm is distinct from 'bbox requires west/south/east/north' then raise; end if;
  end;
  select to_jsonb(a) into strict after_row from prop4you_leadfinder_group.system_areas a where slug_id='geo-lab';
  if after_row is distinct from before_row
     or (select count(*) from prop4you_leadfinder_group.system_areas) is distinct from before_areas
     or (select count(*) from prop4you_leadfinder_group.system_area_aliases) is distinct from before_aliases
     or (select count(*) from prop4you_leadfinder_group.system_area_provider_identities) is distinct from before_identities then
    raise exception 'invalid bbox changed data';
  end if;
  area := prop4you_leadfinder_group.upsert_system_area_projection('geo-world','city','World','CA',p_bbox_west=>-180,p_bbox_south=>-90,p_bbox_east=>180,p_bbox_north=>90);
  if st_xmin(area.bbox) is distinct from -180 or st_ymin(area.bbox) is distinct from -90
     or st_xmax(area.bbox) is distinct from 180 or st_ymax(area.bbox) is distinct from 90 then
    raise exception 'valid boundary bbox rejected or changed';
  end if;
end $$;
\echo 'PASS candidate bbox bounds, replay and failed-update preservation'
set enable_seqscan=off;
explain (costs off) select id from prop4you_leadfinder_group.system_areas where centroid is not null and centroid && st_makeenvelope(-123,36,-121,38,4326);
do $$ declare p json; begin execute 'explain (format json, costs off) select id from prop4you_leadfinder_group.system_areas where centroid is not null and centroid && st_makeenvelope(-123,36,-121,38,4326)' into strict p; if (p::text like '%system_areas_centroid_gist_idx%') is distinct from true then raise exception 'spatial index not present in forced plan'; end if; end $$;
reset enable_seqscan;
\echo 'PASS PostGIS SystemArea replay, SRID, rejection and spatial index eligibility'
