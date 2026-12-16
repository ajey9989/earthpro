--
-- PostgreSQL database dump
--

-- Dumped from database version 16.4 (Debian 16.4-1.pgdg110+2)
-- Dumped by pg_dump version 16.4 (Debian 16.4-1.pgdg110+2)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: public; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA public;


--
-- Name: SCHEMA public; Type: COMMENT; Schema: -; Owner: -
--

COMMENT ON SCHEMA public IS 'standard public schema';


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: agent_runs; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.agent_runs (
    id uuid NOT NULL,
    investigation_id uuid NOT NULL,
    agent character varying(60) NOT NULL,
    model character varying(80) NOT NULL,
    prompt_version character varying(40),
    status character varying(30) NOT NULL,
    data jsonb NOT NULL,
    created_at timestamp with time zone NOT NULL
);


--
-- Name: alembic_version; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.alembic_version (
    version_num character varying(32) NOT NULL
);


--
-- Name: alert_rules; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.alert_rules (
    id uuid NOT NULL,
    owner_id uuid NOT NULL,
    region_id uuid NOT NULL,
    domain character varying(40) NOT NULL,
    metric character varying(60) NOT NULL,
    operator character varying(2) NOT NULL,
    threshold double precision NOT NULL,
    active boolean NOT NULL,
    created_at timestamp with time zone NOT NULL
);


--
-- Name: alerts; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.alerts (
    id uuid NOT NULL,
    rule_id uuid NOT NULL,
    owner_id uuid NOT NULL,
    investigation_id uuid NOT NULL,
    message text NOT NULL,
    value double precision NOT NULL,
    status character varying(20) NOT NULL,
    created_at timestamp with time zone NOT NULL
);


--
-- Name: audit_logs; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.audit_logs (
    id uuid NOT NULL,
    user_id uuid,
    action character varying(80) NOT NULL,
    target character varying(200) NOT NULL,
    created_at timestamp with time zone NOT NULL
);


--
-- Name: change_events; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.change_events (
    id uuid NOT NULL,
    investigation_id uuid NOT NULL,
    region_id uuid NOT NULL,
    kind character varying(50) NOT NULL,
    geometry public.geometry(Geometry,4326) NOT NULL,
    area_ha double precision NOT NULL,
    period_start date NOT NULL,
    period_end date NOT NULL
);


--
-- Name: data_sources; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.data_sources (
    key character varying(50) NOT NULL,
    name character varying(200) NOT NULL,
    url character varying(500) NOT NULL,
    licence text NOT NULL,
    attribution text NOT NULL,
    limitations text NOT NULL,
    requires_credentials character varying(200)
);


--
-- Name: dataset_assets; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.dataset_assets (
    id uuid NOT NULL,
    scene_id uuid NOT NULL,
    name character varying(50) NOT NULL,
    uri text NOT NULL
);


--
-- Name: environmental_measurements; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.environmental_measurements (
    id uuid NOT NULL,
    source_key character varying(50) NOT NULL,
    external_id character varying(150) NOT NULL,
    variable character varying(60) NOT NULL,
    observed_on character varying(10) NOT NULL,
    value double precision NOT NULL,
    geometry public.geometry(Point,4326) NOT NULL
);


--
-- Name: evidence_items; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.evidence_items (
    id uuid NOT NULL,
    investigation_id uuid NOT NULL,
    code character varying(10) NOT NULL,
    domain character varying(40) NOT NULL,
    quality double precision NOT NULL,
    data jsonb NOT NULL
);


--
-- Name: habitat_patches; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.habitat_patches (
    id uuid NOT NULL,
    investigation_id uuid NOT NULL,
    geometry public.geometry(Geometry,4326) NOT NULL,
    area_ha double precision NOT NULL
);


--
-- Name: hypotheses; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.hypotheses (
    id uuid NOT NULL,
    investigation_id uuid NOT NULL,
    key character varying(60) NOT NULL,
    statement text NOT NULL,
    status character varying(40) NOT NULL,
    support_score double precision NOT NULL,
    data jsonb NOT NULL
);


--
-- Name: hypothesis_evidence; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.hypothesis_evidence (
    hypothesis_id uuid NOT NULL,
    evidence_id uuid NOT NULL,
    rule character varying(200) NOT NULL,
    stance character varying(20) NOT NULL,
    weight double precision NOT NULL
);


--
-- Name: ingestion_jobs; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.ingestion_jobs (
    id uuid NOT NULL,
    owner_id uuid NOT NULL,
    region_id uuid NOT NULL,
    source_key character varying(50) NOT NULL,
    status character varying(30) NOT NULL,
    history jsonb NOT NULL,
    params jsonb NOT NULL,
    records integer NOT NULL,
    duplicates integer NOT NULL,
    attempts integer NOT NULL,
    error text,
    created_at timestamp with time zone NOT NULL
);


--
-- Name: investigations; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.investigations (
    id uuid NOT NULL,
    owner_id uuid NOT NULL,
    region_id uuid NOT NULL,
    title character varying(300) NOT NULL,
    status character varying(20) NOT NULL,
    start_date date NOT NULL,
    end_date date NOT NULL,
    params jsonb NOT NULL,
    layers jsonb NOT NULL,
    series jsonb NOT NULL,
    missing jsonb NOT NULL,
    timeline jsonb NOT NULL,
    error text,
    created_at timestamp with time zone NOT NULL,
    finished_at timestamp with time zone
);


--
-- Name: model_predictions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.model_predictions (
    id uuid NOT NULL,
    owner_id uuid NOT NULL,
    model_id uuid NOT NULL,
    inputs jsonb NOT NULL,
    output jsonb NOT NULL,
    created_at timestamp with time zone NOT NULL
);


--
-- Name: model_registry; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.model_registry (
    id uuid NOT NULL,
    name character varying(100) NOT NULL,
    version character varying(60) NOT NULL,
    dataset text NOT NULL,
    preprocessing jsonb NOT NULL,
    training jsonb NOT NULL,
    metrics jsonb NOT NULL,
    artifact_uri text
);


--
-- Name: monitored_regions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.monitored_regions (
    id uuid NOT NULL,
    region_id uuid NOT NULL,
    owner_id uuid NOT NULL,
    interval_days integer NOT NULL,
    active boolean NOT NULL,
    last_run_at timestamp with time zone,
    last_observation character varying(40)
);


--
-- Name: notification_deliveries; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.notification_deliveries (
    id uuid NOT NULL,
    alert_id uuid NOT NULL,
    channel character varying(30) NOT NULL,
    status character varying(20) NOT NULL,
    created_at timestamp with time zone NOT NULL
);


--
-- Name: processing_runs; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.processing_runs (
    id uuid NOT NULL,
    owner_id uuid NOT NULL,
    region_id uuid,
    investigation_id uuid,
    kind character varying(50) NOT NULL,
    status character varying(20) NOT NULL,
    pipeline_version character varying(80) NOT NULL,
    parameters jsonb NOT NULL,
    result jsonb NOT NULL,
    created_at timestamp with time zone NOT NULL
);


--
-- Name: refresh_tokens; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.refresh_tokens (
    id uuid NOT NULL,
    user_id uuid NOT NULL,
    token_hash character varying(64) NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    revoked_at timestamp with time zone
);


--
-- Name: regions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.regions (
    id uuid NOT NULL,
    owner_id uuid NOT NULL,
    name character varying(200) NOT NULL,
    description text NOT NULL,
    geometry public.geometry(Polygon,4326) NOT NULL,
    area_ha double precision NOT NULL,
    meta jsonb NOT NULL,
    created_at timestamp with time zone NOT NULL
);


--
-- Name: report_reviews; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.report_reviews (
    id uuid NOT NULL,
    report_id uuid NOT NULL,
    reviewer_id uuid NOT NULL,
    decision character varying(30) NOT NULL,
    comment text NOT NULL,
    created_at timestamp with time zone NOT NULL
);


--
-- Name: reports; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.reports (
    id uuid NOT NULL,
    investigation_id uuid NOT NULL,
    review_status character varying(30) NOT NULL,
    content jsonb NOT NULL,
    artifact_uri text,
    created_at timestamp with time zone NOT NULL
);


--
-- Name: satellite_scenes; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.satellite_scenes (
    id uuid NOT NULL,
    source_key character varying(50) NOT NULL,
    external_id character varying(200) NOT NULL,
    observed_at timestamp with time zone NOT NULL,
    footprint public.geometry(Geometry,4326) NOT NULL,
    cloud_cover double precision,
    licence text NOT NULL,
    checksum character varying(64) NOT NULL,
    meta jsonb NOT NULL
);


--
-- Name: species_observations; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.species_observations (
    id uuid NOT NULL,
    source_key character varying(50) NOT NULL,
    external_id character varying(100) NOT NULL,
    species character varying(300),
    observed_on character varying(10) NOT NULL,
    geometry public.geometry(Point,4326) NOT NULL,
    sensitive boolean NOT NULL,
    licence text NOT NULL
);


--
-- Name: users; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.users (
    id uuid NOT NULL,
    email character varying(320) NOT NULL,
    full_name character varying(200) NOT NULL,
    password_hash character varying(255) NOT NULL,
    role character varying(20) NOT NULL,
    is_active boolean NOT NULL,
    created_at timestamp with time zone NOT NULL,
    CONSTRAINT ck_users_role CHECK (((role)::text = ANY ((ARRAY['admin'::character varying, 'researcher'::character varying, 'viewer'::character varying, 'reviewer'::character varying])::text[])))
);


--
-- Name: agent_runs agent_runs_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.agent_runs
    ADD CONSTRAINT agent_runs_pkey PRIMARY KEY (id);


--
-- Name: alembic_version alembic_version_pkc; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alembic_version
    ADD CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num);


--
-- Name: alert_rules alert_rules_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alert_rules
    ADD CONSTRAINT alert_rules_pkey PRIMARY KEY (id);


--
-- Name: alerts alerts_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alerts
    ADD CONSTRAINT alerts_pkey PRIMARY KEY (id);


--
-- Name: alerts alerts_rule_id_investigation_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alerts
    ADD CONSTRAINT alerts_rule_id_investigation_id_key UNIQUE (rule_id, investigation_id);


--
-- Name: audit_logs audit_logs_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_pkey PRIMARY KEY (id);


--
-- Name: change_events change_events_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.change_events
    ADD CONSTRAINT change_events_pkey PRIMARY KEY (id);


--
-- Name: data_sources data_sources_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.data_sources
    ADD CONSTRAINT data_sources_pkey PRIMARY KEY (key);


--
-- Name: dataset_assets dataset_assets_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dataset_assets
    ADD CONSTRAINT dataset_assets_pkey PRIMARY KEY (id);


--
-- Name: dataset_assets dataset_assets_scene_id_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dataset_assets
    ADD CONSTRAINT dataset_assets_scene_id_name_key UNIQUE (scene_id, name);


--
-- Name: environmental_measurements environmental_measurements_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.environmental_measurements
    ADD CONSTRAINT environmental_measurements_pkey PRIMARY KEY (id);


--
-- Name: environmental_measurements environmental_measurements_source_key_external_id_variable_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.environmental_measurements
    ADD CONSTRAINT environmental_measurements_source_key_external_id_variable_key UNIQUE (source_key, external_id, variable);


--
-- Name: evidence_items evidence_items_investigation_id_code_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.evidence_items
    ADD CONSTRAINT evidence_items_investigation_id_code_key UNIQUE (investigation_id, code);


--
-- Name: evidence_items evidence_items_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.evidence_items
    ADD CONSTRAINT evidence_items_pkey PRIMARY KEY (id);


--
-- Name: habitat_patches habitat_patches_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.habitat_patches
    ADD CONSTRAINT habitat_patches_pkey PRIMARY KEY (id);


--
-- Name: hypotheses hypotheses_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.hypotheses
    ADD CONSTRAINT hypotheses_pkey PRIMARY KEY (id);


--
-- Name: hypothesis_evidence hypothesis_evidence_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.hypothesis_evidence
    ADD CONSTRAINT hypothesis_evidence_pkey PRIMARY KEY (hypothesis_id, evidence_id, rule);


--
-- Name: ingestion_jobs ingestion_jobs_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ingestion_jobs
    ADD CONSTRAINT ingestion_jobs_pkey PRIMARY KEY (id);


--
-- Name: investigations investigations_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.investigations
    ADD CONSTRAINT investigations_pkey PRIMARY KEY (id);


--
-- Name: model_predictions model_predictions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.model_predictions
    ADD CONSTRAINT model_predictions_pkey PRIMARY KEY (id);


--
-- Name: model_registry model_registry_name_version_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.model_registry
    ADD CONSTRAINT model_registry_name_version_key UNIQUE (name, version);


--
-- Name: model_registry model_registry_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.model_registry
    ADD CONSTRAINT model_registry_pkey PRIMARY KEY (id);


--
-- Name: monitored_regions monitored_regions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.monitored_regions
    ADD CONSTRAINT monitored_regions_pkey PRIMARY KEY (id);


--
-- Name: monitored_regions monitored_regions_region_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.monitored_regions
    ADD CONSTRAINT monitored_regions_region_id_key UNIQUE (region_id);


--
-- Name: notification_deliveries notification_deliveries_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.notification_deliveries
    ADD CONSTRAINT notification_deliveries_pkey PRIMARY KEY (id);


--
-- Name: processing_runs processing_runs_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.processing_runs
    ADD CONSTRAINT processing_runs_pkey PRIMARY KEY (id);


--
-- Name: refresh_tokens refresh_tokens_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.refresh_tokens
    ADD CONSTRAINT refresh_tokens_pkey PRIMARY KEY (id);


--
-- Name: refresh_tokens refresh_tokens_token_hash_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.refresh_tokens
    ADD CONSTRAINT refresh_tokens_token_hash_key UNIQUE (token_hash);


--
-- Name: regions regions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.regions
    ADD CONSTRAINT regions_pkey PRIMARY KEY (id);


--
-- Name: report_reviews report_reviews_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.report_reviews
    ADD CONSTRAINT report_reviews_pkey PRIMARY KEY (id);


--
-- Name: reports reports_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reports
    ADD CONSTRAINT reports_pkey PRIMARY KEY (id);


--
-- Name: satellite_scenes satellite_scenes_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.satellite_scenes
    ADD CONSTRAINT satellite_scenes_pkey PRIMARY KEY (id);


--
-- Name: satellite_scenes satellite_scenes_source_key_external_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.satellite_scenes
    ADD CONSTRAINT satellite_scenes_source_key_external_id_key UNIQUE (source_key, external_id);


--
-- Name: species_observations species_observations_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.species_observations
    ADD CONSTRAINT species_observations_pkey PRIMARY KEY (id);


--
-- Name: species_observations species_observations_source_key_external_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.species_observations
    ADD CONSTRAINT species_observations_source_key_external_id_key UNIQUE (source_key, external_id);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- Name: idx_change_events_geometry; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_change_events_geometry ON public.change_events USING gist (geometry);


--
-- Name: idx_environmental_measurements_geometry; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_environmental_measurements_geometry ON public.environmental_measurements USING gist (geometry);


--
-- Name: idx_habitat_patches_geometry; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_habitat_patches_geometry ON public.habitat_patches USING gist (geometry);


--
-- Name: idx_regions_geometry; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_regions_geometry ON public.regions USING gist (geometry);


--
-- Name: idx_satellite_scenes_footprint; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_satellite_scenes_footprint ON public.satellite_scenes USING gist (footprint);


--
-- Name: idx_species_observations_geometry; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_species_observations_geometry ON public.species_observations USING gist (geometry);


--
-- Name: ix_agent_runs_created_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_agent_runs_created_at ON public.agent_runs USING btree (created_at);


--
-- Name: ix_agent_runs_investigation_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_agent_runs_investigation_id ON public.agent_runs USING btree (investigation_id);


--
-- Name: ix_alert_rules_created_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_alert_rules_created_at ON public.alert_rules USING btree (created_at);


--
-- Name: ix_alert_rules_owner_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_alert_rules_owner_id ON public.alert_rules USING btree (owner_id);


--
-- Name: ix_alert_rules_region_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_alert_rules_region_id ON public.alert_rules USING btree (region_id);


--
-- Name: ix_alerts_created_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_alerts_created_at ON public.alerts USING btree (created_at);


--
-- Name: ix_alerts_investigation_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_alerts_investigation_id ON public.alerts USING btree (investigation_id);


--
-- Name: ix_alerts_owner_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_alerts_owner_id ON public.alerts USING btree (owner_id);


--
-- Name: ix_alerts_rule_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_alerts_rule_id ON public.alerts USING btree (rule_id);


--
-- Name: ix_alerts_status; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_alerts_status ON public.alerts USING btree (status);


--
-- Name: ix_audit_logs_action; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_audit_logs_action ON public.audit_logs USING btree (action);


--
-- Name: ix_audit_logs_created_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_audit_logs_created_at ON public.audit_logs USING btree (created_at);


--
-- Name: ix_audit_logs_user_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_audit_logs_user_id ON public.audit_logs USING btree (user_id);


--
-- Name: ix_change_events_investigation_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_change_events_investigation_id ON public.change_events USING btree (investigation_id);


--
-- Name: ix_change_events_kind; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_change_events_kind ON public.change_events USING btree (kind);


--
-- Name: ix_change_events_region_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_change_events_region_id ON public.change_events USING btree (region_id);


--
-- Name: ix_dataset_assets_scene_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_dataset_assets_scene_id ON public.dataset_assets USING btree (scene_id);


--
-- Name: ix_environmental_measurements_observed_on; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_environmental_measurements_observed_on ON public.environmental_measurements USING btree (observed_on);


--
-- Name: ix_environmental_measurements_variable; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_environmental_measurements_variable ON public.environmental_measurements USING btree (variable);


--
-- Name: ix_evidence_data_gin; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_evidence_data_gin ON public.evidence_items USING gin (data);


--
-- Name: ix_evidence_items_investigation_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_evidence_items_investigation_id ON public.evidence_items USING btree (investigation_id);


--
-- Name: ix_habitat_patches_investigation_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_habitat_patches_investigation_id ON public.habitat_patches USING btree (investigation_id);


--
-- Name: ix_hypotheses_investigation_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_hypotheses_investigation_id ON public.hypotheses USING btree (investigation_id);


--
-- Name: ix_ingestion_jobs_created_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_ingestion_jobs_created_at ON public.ingestion_jobs USING btree (created_at);


--
-- Name: ix_ingestion_jobs_owner_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_ingestion_jobs_owner_id ON public.ingestion_jobs USING btree (owner_id);


--
-- Name: ix_ingestion_jobs_region_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_ingestion_jobs_region_id ON public.ingestion_jobs USING btree (region_id);


--
-- Name: ix_ingestion_jobs_status; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_ingestion_jobs_status ON public.ingestion_jobs USING btree (status);


--
-- Name: ix_investigations_created_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_investigations_created_at ON public.investigations USING btree (created_at);


--
-- Name: ix_investigations_owner_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_investigations_owner_id ON public.investigations USING btree (owner_id);


--
-- Name: ix_investigations_region_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_investigations_region_id ON public.investigations USING btree (region_id);


--
-- Name: ix_investigations_status; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_investigations_status ON public.investigations USING btree (status);


--
-- Name: ix_model_predictions_created_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_model_predictions_created_at ON public.model_predictions USING btree (created_at);


--
-- Name: ix_model_predictions_model_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_model_predictions_model_id ON public.model_predictions USING btree (model_id);


--
-- Name: ix_model_predictions_owner_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_model_predictions_owner_id ON public.model_predictions USING btree (owner_id);


--
-- Name: ix_monitored_regions_owner_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_monitored_regions_owner_id ON public.monitored_regions USING btree (owner_id);


--
-- Name: ix_monitored_regions_region_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_monitored_regions_region_id ON public.monitored_regions USING btree (region_id);


--
-- Name: ix_notification_deliveries_alert_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_notification_deliveries_alert_id ON public.notification_deliveries USING btree (alert_id);


--
-- Name: ix_notification_deliveries_created_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_notification_deliveries_created_at ON public.notification_deliveries USING btree (created_at);


--
-- Name: ix_processing_runs_created_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_processing_runs_created_at ON public.processing_runs USING btree (created_at);


--
-- Name: ix_processing_runs_investigation_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_processing_runs_investigation_id ON public.processing_runs USING btree (investigation_id);


--
-- Name: ix_processing_runs_owner_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_processing_runs_owner_id ON public.processing_runs USING btree (owner_id);


--
-- Name: ix_processing_runs_region_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_processing_runs_region_id ON public.processing_runs USING btree (region_id);


--
-- Name: ix_processing_runs_status; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_processing_runs_status ON public.processing_runs USING btree (status);


--
-- Name: ix_refresh_tokens_user_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_refresh_tokens_user_id ON public.refresh_tokens USING btree (user_id);


--
-- Name: ix_regions_created_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_regions_created_at ON public.regions USING btree (created_at);


--
-- Name: ix_regions_owner_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_regions_owner_id ON public.regions USING btree (owner_id);


--
-- Name: ix_report_reviews_created_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_report_reviews_created_at ON public.report_reviews USING btree (created_at);


--
-- Name: ix_report_reviews_report_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_report_reviews_report_id ON public.report_reviews USING btree (report_id);


--
-- Name: ix_report_reviews_reviewer_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_report_reviews_reviewer_id ON public.report_reviews USING btree (reviewer_id);


--
-- Name: ix_reports_created_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_reports_created_at ON public.reports USING btree (created_at);


--
-- Name: ix_reports_investigation_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_reports_investigation_id ON public.reports USING btree (investigation_id);


--
-- Name: ix_satellite_scenes_observed_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_satellite_scenes_observed_at ON public.satellite_scenes USING btree (observed_at);


--
-- Name: ix_species_observations_species; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_species_observations_species ON public.species_observations USING btree (species);


--
-- Name: ix_users_created_at; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_users_created_at ON public.users USING btree (created_at);


--
-- Name: ix_users_email; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX ix_users_email ON public.users USING btree (email);


--
-- Name: agent_runs agent_runs_investigation_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.agent_runs
    ADD CONSTRAINT agent_runs_investigation_id_fkey FOREIGN KEY (investigation_id) REFERENCES public.investigations(id) ON DELETE CASCADE;


--
-- Name: alert_rules alert_rules_owner_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alert_rules
    ADD CONSTRAINT alert_rules_owner_id_fkey FOREIGN KEY (owner_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: alert_rules alert_rules_region_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alert_rules
    ADD CONSTRAINT alert_rules_region_id_fkey FOREIGN KEY (region_id) REFERENCES public.regions(id) ON DELETE CASCADE;


--
-- Name: alerts alerts_investigation_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alerts
    ADD CONSTRAINT alerts_investigation_id_fkey FOREIGN KEY (investigation_id) REFERENCES public.investigations(id) ON DELETE CASCADE;


--
-- Name: alerts alerts_owner_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alerts
    ADD CONSTRAINT alerts_owner_id_fkey FOREIGN KEY (owner_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: alerts alerts_rule_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alerts
    ADD CONSTRAINT alerts_rule_id_fkey FOREIGN KEY (rule_id) REFERENCES public.alert_rules(id) ON DELETE CASCADE;


--
-- Name: audit_logs audit_logs_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE SET NULL;


--
-- Name: change_events change_events_investigation_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.change_events
    ADD CONSTRAINT change_events_investigation_id_fkey FOREIGN KEY (investigation_id) REFERENCES public.investigations(id) ON DELETE CASCADE;


--
-- Name: change_events change_events_region_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.change_events
    ADD CONSTRAINT change_events_region_id_fkey FOREIGN KEY (region_id) REFERENCES public.regions(id) ON DELETE CASCADE;


--
-- Name: dataset_assets dataset_assets_scene_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dataset_assets
    ADD CONSTRAINT dataset_assets_scene_id_fkey FOREIGN KEY (scene_id) REFERENCES public.satellite_scenes(id) ON DELETE CASCADE;


--
-- Name: environmental_measurements environmental_measurements_source_key_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.environmental_measurements
    ADD CONSTRAINT environmental_measurements_source_key_fkey FOREIGN KEY (source_key) REFERENCES public.data_sources(key);


--
-- Name: evidence_items evidence_items_investigation_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.evidence_items
    ADD CONSTRAINT evidence_items_investigation_id_fkey FOREIGN KEY (investigation_id) REFERENCES public.investigations(id) ON DELETE CASCADE;


--
-- Name: habitat_patches habitat_patches_investigation_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.habitat_patches
    ADD CONSTRAINT habitat_patches_investigation_id_fkey FOREIGN KEY (investigation_id) REFERENCES public.investigations(id) ON DELETE CASCADE;


--
-- Name: hypotheses hypotheses_investigation_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.hypotheses
    ADD CONSTRAINT hypotheses_investigation_id_fkey FOREIGN KEY (investigation_id) REFERENCES public.investigations(id) ON DELETE CASCADE;


--
-- Name: hypothesis_evidence hypothesis_evidence_evidence_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.hypothesis_evidence
    ADD CONSTRAINT hypothesis_evidence_evidence_id_fkey FOREIGN KEY (evidence_id) REFERENCES public.evidence_items(id) ON DELETE CASCADE;


--
-- Name: hypothesis_evidence hypothesis_evidence_hypothesis_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.hypothesis_evidence
    ADD CONSTRAINT hypothesis_evidence_hypothesis_id_fkey FOREIGN KEY (hypothesis_id) REFERENCES public.hypotheses(id) ON DELETE CASCADE;


--
-- Name: ingestion_jobs ingestion_jobs_owner_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ingestion_jobs
    ADD CONSTRAINT ingestion_jobs_owner_id_fkey FOREIGN KEY (owner_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: ingestion_jobs ingestion_jobs_region_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ingestion_jobs
    ADD CONSTRAINT ingestion_jobs_region_id_fkey FOREIGN KEY (region_id) REFERENCES public.regions(id) ON DELETE CASCADE;


--
-- Name: ingestion_jobs ingestion_jobs_source_key_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ingestion_jobs
    ADD CONSTRAINT ingestion_jobs_source_key_fkey FOREIGN KEY (source_key) REFERENCES public.data_sources(key);


--
-- Name: investigations investigations_owner_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.investigations
    ADD CONSTRAINT investigations_owner_id_fkey FOREIGN KEY (owner_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: investigations investigations_region_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.investigations
    ADD CONSTRAINT investigations_region_id_fkey FOREIGN KEY (region_id) REFERENCES public.regions(id) ON DELETE CASCADE;


--
-- Name: model_predictions model_predictions_model_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.model_predictions
    ADD CONSTRAINT model_predictions_model_id_fkey FOREIGN KEY (model_id) REFERENCES public.model_registry(id) ON DELETE CASCADE;


--
-- Name: model_predictions model_predictions_owner_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.model_predictions
    ADD CONSTRAINT model_predictions_owner_id_fkey FOREIGN KEY (owner_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: monitored_regions monitored_regions_owner_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.monitored_regions
    ADD CONSTRAINT monitored_regions_owner_id_fkey FOREIGN KEY (owner_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: monitored_regions monitored_regions_region_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.monitored_regions
    ADD CONSTRAINT monitored_regions_region_id_fkey FOREIGN KEY (region_id) REFERENCES public.regions(id) ON DELETE CASCADE;


--
-- Name: notification_deliveries notification_deliveries_alert_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.notification_deliveries
    ADD CONSTRAINT notification_deliveries_alert_id_fkey FOREIGN KEY (alert_id) REFERENCES public.alerts(id) ON DELETE CASCADE;


--
-- Name: processing_runs processing_runs_investigation_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.processing_runs
    ADD CONSTRAINT processing_runs_investigation_id_fkey FOREIGN KEY (investigation_id) REFERENCES public.investigations(id) ON DELETE CASCADE;


--
-- Name: processing_runs processing_runs_owner_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.processing_runs
    ADD CONSTRAINT processing_runs_owner_id_fkey FOREIGN KEY (owner_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: processing_runs processing_runs_region_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.processing_runs
    ADD CONSTRAINT processing_runs_region_id_fkey FOREIGN KEY (region_id) REFERENCES public.regions(id) ON DELETE CASCADE;


--
-- Name: refresh_tokens refresh_tokens_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.refresh_tokens
    ADD CONSTRAINT refresh_tokens_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: regions regions_owner_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.regions
    ADD CONSTRAINT regions_owner_id_fkey FOREIGN KEY (owner_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: report_reviews report_reviews_report_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.report_reviews
    ADD CONSTRAINT report_reviews_report_id_fkey FOREIGN KEY (report_id) REFERENCES public.reports(id) ON DELETE CASCADE;


--
-- Name: report_reviews report_reviews_reviewer_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.report_reviews
    ADD CONSTRAINT report_reviews_reviewer_id_fkey FOREIGN KEY (reviewer_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: reports reports_investigation_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reports
    ADD CONSTRAINT reports_investigation_id_fkey FOREIGN KEY (investigation_id) REFERENCES public.investigations(id) ON DELETE CASCADE;


--
-- Name: satellite_scenes satellite_scenes_source_key_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.satellite_scenes
    ADD CONSTRAINT satellite_scenes_source_key_fkey FOREIGN KEY (source_key) REFERENCES public.data_sources(key);


--
-- Name: species_observations species_observations_source_key_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.species_observations
    ADD CONSTRAINT species_observations_source_key_fkey FOREIGN KEY (source_key) REFERENCES public.data_sources(key);


--
-- PostgreSQL database dump complete
--

