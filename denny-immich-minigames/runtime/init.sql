\set ON_ERROR_STOP on
\getenv player_password PLAYER_PASSWORD
\getenv immich_password IMMICH_DB_PASSWORD

-- Only this app's new PostgreSQL cluster runs this file. No DDL or grants in Immich.
BEGIN;
CREATE EXTENSION vector;
CREATE EXTENSION postgres_fdw;
CREATE ROLE player LOGIN PASSWORD :'player_password';
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
CREATE SCHEMA minigames AUTHORIZATION player;

-- The first verified API key fixes the library for the lifetime of the game history.
CREATE TABLE public.library (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    owner_id uuid NOT NULL
);
GRANT SELECT, INSERT (owner_id) ON public.library TO player;

-- Only the local DB administrator can use this mapping. The player role can
-- read the projections below, never the foreign tables or server credentials.
CREATE SCHEMA source;
CREATE SERVER photos FOREIGN DATA WRAPPER postgres_fdw OPTIONS (
    host 'immich_postgres_1', dbname 'immich', port '5432', connect_timeout '5',
    updatable 'false', truncatable 'false', fetch_size '1000', use_remote_estimate 'true'
);
CREATE USER MAPPING FOR CURRENT_USER SERVER photos
    OPTIONS (user 'immich', password :'immich_password');

CREATE TYPE album_user_role_enum AS ENUM ('owner', 'editor', 'viewer');
CREATE TYPE assets_status_enum AS ENUM ('active', 'trashed', 'deleted');
CREATE TYPE asset_visibility_enum AS ENUM ('archive', 'timeline', 'hidden', 'locked');
CREATE FOREIGN TABLE source.asset (
    id uuid, "ownerId" uuid, type varchar, "fileCreatedAt" timestamptz,
    "localDateTime" timestamptz, "originalFileName" varchar, "stackId" uuid,
    visibility asset_visibility_enum, status assets_status_enum, "isFavorite" boolean,
    width integer, height integer, "deletedAt" timestamptz, "isOffline" boolean
) SERVER photos OPTIONS (schema_name 'public');
CREATE FOREIGN TABLE source.asset_exif (
    "assetId" uuid, latitude float8, longitude float8, city varchar, state varchar, country varchar
) SERVER photos OPTIONS (schema_name 'public');
CREATE FOREIGN TABLE source.asset_file (
    id uuid, "assetId" uuid, type varchar
) SERVER photos OPTIONS (schema_name 'public');
CREATE FOREIGN TABLE source.person (
    "personGroupId" uuid, "ownerId" uuid, name varchar, "birthDate" date,
    "thumbnailPath" varchar, "isHidden" boolean, "faceAssetId" uuid
) SERVER photos OPTIONS (schema_name 'public');
CREATE FOREIGN TABLE source.asset_face (
    id uuid, "assetId" uuid, "personGroupId" uuid, "isVisible" boolean, "deletedAt" timestamptz,
    "imageWidth" integer, "imageHeight" integer, "boundingBoxX1" integer, "boundingBoxX2" integer,
    "boundingBoxY1" integer, "boundingBoxY2" integer, "updatedAt" timestamptz
) SERVER photos OPTIONS (schema_name 'public');
CREATE FOREIGN TABLE source.album (
    id uuid, "albumName" varchar, "albumThumbnailAssetId" uuid, "deletedAt" timestamptz
) SERVER photos OPTIONS (schema_name 'public');
CREATE FOREIGN TABLE source.album_user (
    "albumId" uuid, "userId" uuid, role album_user_role_enum
) SERVER photos OPTIONS (schema_name 'public');
CREATE FOREIGN TABLE source.album_asset (
    "albumId" uuid, "assetId" uuid, "updatedAt" timestamptz
) SERVER photos OPTIONS (schema_name 'public');
CREATE FOREIGN TABLE source.face_search (
    "faceId" uuid, embedding vector
) SERVER photos OPTIONS (schema_name 'public');
CREATE FOREIGN TABLE source.smart_search (
    "assetId" uuid, embedding vector
) SERVER photos OPTIONS (schema_name 'public');

-- Keep the scope on each relation, including direct lookups by UUID.
CREATE VIEW public.asset AS
    SELECT * FROM source.asset
    WHERE "ownerId" = (SELECT owner_id FROM public.library)
        AND "deletedAt" IS NULL AND NOT "isOffline"
        AND status = 'active' AND visibility = 'timeline';
CREATE VIEW public.asset_exif AS
    SELECT x.* FROM source.asset_exif x JOIN public.asset a ON a.id = x."assetId";
CREATE VIEW public.asset_file AS
    SELECT f.* FROM source.asset_file f JOIN public.asset a ON a.id = f."assetId"
    WHERE f.type = 'thumbnail';
CREATE VIEW public.asset_face AS
    SELECT f.*, f."personGroupId" AS "personId"
    FROM source.asset_face f JOIN public.asset a ON a.id = f."assetId"
    WHERE f."deletedAt" IS NULL AND f."isVisible";
CREATE VIEW public.person AS
    SELECT p."personGroupId" AS id, p."ownerId", p.name, p."birthDate",
           p."isHidden", 'available'::varchar AS "thumbnailPath"
    FROM source.person p JOIN public.asset_face f ON f.id = p."faceAssetId"
    WHERE p."ownerId" = (SELECT owner_id FROM public.library)
        AND NOT p."isHidden" AND p."thumbnailPath" <> '';
CREATE VIEW public.album AS
    SELECT b.id, u."userId" AS "ownerId", b."albumName", b."deletedAt",
           a.id AS "albumThumbnailAssetId"
    FROM source.album b JOIN source.album_user u ON u."albumId" = b.id
    LEFT JOIN public.asset a ON b."albumThumbnailAssetId" = a.id
    WHERE u."userId" = (SELECT owner_id FROM public.library)
        AND u.role = 'owner' AND b."deletedAt" IS NULL;
CREATE VIEW public.album_asset AS
    SELECT m.* FROM source.album_asset m
    JOIN public.asset a ON a.id = m."assetId"
    JOIN public.album b ON b.id = m."albumId";
CREATE VIEW public.face_search AS
    SELECT s.* FROM source.face_search s JOIN public.asset_face f ON f.id = s."faceId";
CREATE VIEW public.smart_search AS
    SELECT s.* FROM source.smart_search s JOIN public.asset a ON a.id = s."assetId";

GRANT SELECT ON public.asset, public.asset_exif, public.asset_file, public.asset_face,
    public.person, public.album, public.album_asset, public.face_search, public.smart_search TO player;
COMMIT;
