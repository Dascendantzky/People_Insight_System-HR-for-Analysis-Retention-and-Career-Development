import json
import logging
from pathlib import Path

import pandas as pd
from flask import Flask, jsonify, render_template_string, request, send_from_directory

import cost_benefit_simulator as cost_model


BASE_DIR = Path(__file__).resolve().parent

app = Flask(__name__)
app.logger.setLevel(logging.INFO)

JOB_OPTIONS = {
    "Communications and IT sector": {
        "Administration": ["Administrative manager","Manger assistant","Secretariat"],
        "Customers service": ["Customer services representative","IT specialist","Receptionist","Secretariat","Supervisor"],
        "HR": ["Consultant"],
        "Information technology": ["Cybersecurity director","IT specialist","Project manager"],
        "Marketing": ["Marketing Specialist"],
        "Processes": ["Data entry operator","Operations Supervisor","Project manager","Purchase specialist"],
        "Relations": ["Relationships Specialist"],
        "Safety & Security": ["Security and safety specialist"],
        "Sales": ["Sales executive","Sales representative"],
        "Technical support": ["IT specialist"],
    },
    "Economic sector": {
        "Accounting": ["Accountant"],
        "Administration": ["Administrative manager","Manger assistant","Marketing Specialist","Secretariat"],
        "Customers service": ["Customer services representative"],
        "HR": ["Hiring specialist","Scribe"],
        "Information technology": ["IT specialist"],
        "Marketing": ["Marketing Specialist"],
        "Processes": ["Operations Supervisor","Scribe"],
        "Relations": ["Relationships Specialist"],
        "Safety & Security": ["Security and safety specialist"],
        "Sales": ["Administrative manager","After sales service manager","Sales representative","Salesman","Supervisor"],
    },
    "Education sector": {
        "Accounting": ["Accountant"],
        "Administration": ["Administrative manager","Coordinator","Manger assistant","Receptionist","Supervisor"],
        "Customers service": ["Customer services representative","Manger assistant"],
        "Information technology": ["IT specialist"],
        "Relations": ["Coordinator","Relations manager"],
        "Safety & Security": ["Security and safety specialist"],
        "Sales": ["Sales executive","Sales representative"],
        "Teaching": ["HR Specialist","Lecturer","Teacher","Trainer"],
        "Technical support": ["Engineer","IT specialist"],
        "Training": ["Teacher","Trainer"],
    },
    "Energy sector": {
        "Accounting": ["Accountant","Financial Analyst"],
        "Administration": ["Administrative manager","Secretariat","Supervisor"],
        "Customers service": ["Customer services representative"],
        "HR": ["Coordinator","HR Specialist","Hiring specialist"],
        "Information technology": ["IT specialist"],
        "Marketing": ["Marketing Specialist"],
        "Processes": ["Electrical engineer","Engineer","Mechanical engineer","Operations Supervisor","Quality Specialist"],
        "Relations": ["Coordinator","Relations manager"],
        "Safety & Security": ["Security and safety specialist"],
        "Sales": ["Purchase specialist","Sales executive","Sales representative"],
    },
    "Engineering consulting companies": {
        "Customers service": ["Customer services representative"],
        "HR": ["HR Specialist"],
        "Processes": ["Civil engineer","Project Engineer","Project manager"],
        "Relations": ["Relationships Specialist"],
        "Studies and design": ["Civil engineer","Graphic designer"],
    },
    "Environment, Water, and Agriculture sector": {
        "Accounting": ["Accountant"],
        "Administration": ["Administrative manager","Manger assistant"],
        "Customers service": ["Customer services representative","Receptionist"],
        "HR": ["HR Specialist","Hiring specialist"],
        "Processes": ["Chemical Engineer","Driver","Purchase specialist","Quality Specialist"],
        "Safety & Security": ["Security and safety specialist"],
        "Sales": ["Purchase specialist","Sales executive"],
        "Technical support": ["IT specialist"],
    },
    "Financial sector": {
        "Accounting": ["Accountant","Admin accountant","Financial Analyst","Reports Manager","Scribe","Supervisor"],
        "Administration": ["Admin accountant","Administrative manager","Financial Manager","Manger assistant","Secretariat"],
        "Banking operations": ["Banking operations"],
        "Customers service": ["Customer services representative","Receptionist"],
        "HR": ["Coordinator","HR Specialist","Hiring specialist"],
        "Information technology": ["IT specialist"],
        "Marketing": ["Marketing Specialist"],
        "Processes": ["Business partners","Data entry operator","Financial Analyst","Financial Manager","Head of treasury","Operations Supervisor","Project manager","Scribe"],
        "Relations": ["Relations manager","Relationships Specialist"],
        "Safety & Security": ["Security and safety specialist"],
        "Sales": ["Admin accountant","Consultant","Sales executive","Sales representative","Salesman","Supervisor"],
        "Technical support": ["Data entry operator","IT specialist"],
        "Treasury": ["Administrative manager","Head of treasury","Treasury agent"],
    },
    "Food production sector": {
        "Accounting": ["Accountant"],
        "Administration": ["Administrative manager","Manger assistant","Marketing Specialist","Supervisor"],
        "Customers service": ["Customer services representative","Receptionist"],
        "HR": ["Hiring specialist","Supervisor"],
        "Marketing": ["Marketing Specialist"],
        "Processes": ["Data entry operator","Driver","Electrical engineer","Lab specialist","Manger assistant","Operations Supervisor","Quality Specialist","Quality controller"],
        "Production": ["Production supervisor"],
        "Relations": ["Relationships Specialist"],
        "Safety & Security": ["Security and safety specialist"],
        "Sales": ["Administrative manager","Consultant","Purchase specialist","Relationships Specialist","Sales executive","Sales representative","Salesman","Supervisor"],
        "Technical support": ["Electrical engineer","Engineer","IT specialist","Mechanical engineer"],
    },
    "Industry sector": {
        "Accounting": ["Accountant"],
        "Administration": ["Administrative manager","Manger assistant"],
        "Engineering": ["Project manager"],
        "HR": ["HR Specialist","Hiring specialist"],
        "Information technology": ["Application specialist"],
        "Marketing": ["Marketing Specialist"],
        "Processes": ["Civil engineer","Data entry operator","Operation and Maintenance Manager (Acting)","Quality Specialist","Warehouse officer"],
        "Production": ["Production supervisor"],
        "Relations": ["Relationships Specialist"],
        "Safety & Security": ["Engineer","Supervisor"],
        "Sales": ["Consultant","Purchase specialist","Supervisor"],
        "Technical support": ["Mechanical engineer"],
    },
    "Law firm": {
        "Legal Affairs": ["Customer services representative","Lawyer"],
    },
    "Media sector": {
        "Administration": ["Administrative manager","Graphic designer","Scribe","Supervisor"],
        "Customers service": ["Receptionist"],
        "HR": ["Hiring specialist"],
        "Processes": ["Graphic designer","Project manager"],
        "Relations": ["Relations manager"],
        "Sales": ["Salesman"],
    },
    "Medical sector": {
        "Accounting": ["Accountant"],
        "Administration": ["Administrative manager","HR Specialist","Manger assistant","Marketing Specialist","Reports Manager","Secretariat","Supervisor"],
        "Customers service": ["Customer services representative","Nurse","Receptionist","Sales representative","Social worker","Supervisor"],
        "HR": ["Coordinator","HR Specialist"],
        "Information technology": ["Application specialist"],
        "Marketing": ["Marketing Specialist"],
        "Medical service": ["Supervisor"],
        "Patient Affairs": ["Data entry operator","Dentist","Doctor","Lab specialist","Nurse","Nutrition specialist","Pharmacist","Radiographer","Receptionist","Supervisor"],
        "Processes": ["Administrative manager","Consultant","Data entry operator","Insurance officer","Operations Supervisor","Sales representative","Supervisor"],
        "Relations": ["Coordinator","Relations manager","Relationships Specialist"],
        "Safety & Security": ["Security and safety specialist"],
        "Sales": ["Sales representative","Salesman"],
        "Technical support": ["IT specialist"],
    },
    "Restaurant sector": {
        "Administration": ["Administrative manager"],
        "Processes": ["Manger assistant"],
    },
    "Tourism sector": {
        "Accounting": ["Accountant","Admin accountant"],
        "Administration": ["Administrative manager","Manger assistant","Supervisor"],
        "Customers service": ["Customer services representative","Receptionist","Supervisor"],
        "HR": ["Hiring specialist","Manger assistant"],
        "Information technology": ["IT specialist"],
        "Relations": ["Relations manager","Relationships Specialist"],
        "Safety & Security": ["Security and safety specialist"],
        "Technical support": ["Supervisor"],
    },
    "Transport sector": {
        "Accounting": ["Accountant"],
        "Administration": ["Administrative manager","Manger assistant","Scribe","Supervisor"],
        "Customers service": ["Customer services representative","Receptionist"],
        "HR": ["Coordinator","HR Specialist"],
        "Information technology": ["IT specialist"],
        "Marketing": ["Marketing Specialist"],
        "Processes": ["Chemical Engineer","Data entry operator","Operations Supervisor","Passenger services assistant","Purchase specialist","Warehouse officer"],
        "Production": ["Production supervisor"],
        "Relations": ["Coordinator","Relations manager","Relationships Specialist"],
        "Safety & Security": ["Security and safety specialist"],
        "Sales": ["Purchase specialist","Sales executive","Sales representative","Salesman"],
        "Technical support": ["Electrical engineer","Engineer"],
        "Training": ["Trainer"],
    },
    "Communications and IT sector": {
        "Administration": ["Administrative manager","Manger assistant","Secretariat"],
        "Customers service": ["Customer services representative","IT specialist","Receptionist","Secretariat","Supervisor"],
        "HR": ["Consultant"],
        "Information technology": ["Cybersecurity director","IT specialist","Project manager"],
        "Marketing": ["Marketing Specialist"],
        "Processes": ["Data entry operator","Operations Supervisor","Project manager","Purchase specialist"],
        "Relations": ["Relationships Specialist"],
        "Safety & Security": ["Security and safety specialist"],
        "Sales": ["Sales executive","Sales representative"],
        "Technical support": ["IT specialist"],
    },
    "Economic sector": {
        "Accounting": ["Accountant"],
        "Administration": ["Administrative manager","Manger assistant","Marketing Specialist","Secretariat"],
        "Customers service": ["Customer services representative"],
        "HR": ["Hiring specialist","Scribe"],
        "Information technology": ["IT specialist"],
        "Marketing": ["Marketing Specialist"],
        "Processes": ["Operations Supervisor","Scribe"],
        "Relations": ["Relationships Specialist"],
        "Safety & Security": ["Security and safety specialist"],
        "Sales": ["Administrative manager","After sales service manager","Sales representative","Salesman","Supervisor"],
    },
    "Education sector": {
        "Accounting": ["Accountant"],
        "Administration": ["Administrative manager","Coordinator","Manger assistant","Receptionist","Supervisor"],
        "Customers service": ["Customer services representative","Manger assistant"],
        "Information technology": ["IT specialist"],
        "Relations": ["Coordinator","Relations manager"],
        "Safety & Security": ["Security and safety specialist"],
        "Sales": ["Sales executive","Sales representative"],
        "Teaching": ["HR Specialist","Lecturer","Teacher","Trainer"],
        "Technical support": ["Engineer","IT specialist"],
        "Training": ["Teacher","Trainer"],
    },
    "Energy sector": {
        "Accounting": ["Accountant","Financial Analyst"],
        "Administration": ["Administrative manager","Secretariat","Supervisor"],
        "Customers service": ["Customer services representative"],
        "HR": ["Coordinator","HR Specialist","Hiring specialist"],
        "Information technology": ["IT specialist"],
        "Marketing": ["Marketing Specialist"],
        "Processes": ["Electrical engineer","Engineer","Mechanical engineer","Operations Supervisor","Quality Specialist"],
        "Relations": ["Coordinator","Relations manager"],
        "Safety & Security": ["Security and safety specialist"],
        "Sales": ["Purchase specialist","Sales executive","Sales representative"],
    },
    "Engineering consulting companies": {
        "Customers service": ["Customer services representative"],
        "HR": ["HR Specialist"],
        "Processes": ["Civil engineer","Project Engineer","Project manager"],
        "Relations": ["Relationships Specialist"],
        "Studies and design": ["Civil engineer","Graphic designer"],
    },
    "Environment, Water, and Agriculture sector": {
        "Accounting": ["Accountant"],
        "Administration": ["Administrative manager","Manger assistant"],
        "Customers service": ["Customer services representative","Receptionist"],
        "HR": ["HR Specialist","Hiring specialist"],
        "Processes": ["Chemical Engineer","Driver","Purchase specialist","Quality Specialist"],
        "Safety & Security": ["Security and safety specialist"],
        "Sales": ["Purchase specialist","Sales executive"],
        "Technical support": ["IT specialist"],
    },
    "Financial sector": {
        "Accounting": ["Accountant","Admin accountant","Financial Analyst","Reports Manager","Scribe","Supervisor"],
        "Administration": ["Admin accountant","Administrative manager","Financial Manager","Manger assistant","Secretariat"],
        "Banking operations": ["Banking operations"],
        "Customers service": ["Customer services representative","Receptionist"],
        "HR": ["Coordinator","HR Specialist","Hiring specialist"],
        "Information technology": ["IT specialist"],
        "Marketing": ["Marketing Specialist"],
        "Processes": ["Business partners","Data entry operator","Financial Analyst","Financial Manager","Head of treasury","Operations Supervisor","Project manager","Scribe"],
        "Relations": ["Relations manager","Relationships Specialist"],
        "Safety & Security": ["Security and safety specialist"],
        "Sales": ["Admin accountant","Consultant","Sales executive","Sales representative","Salesman","Supervisor"],
        "Technical support": ["Data entry operator","IT specialist"],
        "Treasury": ["Administrative manager","Head of treasury","Treasury agent"],
    },
    "Food production sector": {
        "Accounting": ["Accountant"],
        "Administration": ["Administrative manager","Manger assistant","Marketing Specialist","Supervisor"],
        "Customers service": ["Customer services representative","Receptionist"],
        "HR": ["Hiring specialist","Supervisor"],
        "Marketing": ["Marketing Specialist"],
        "Processes": ["Data entry operator","Driver","Electrical engineer","Lab specialist","Manger assistant","Operations Supervisor","Quality Specialist","Quality controller"],
        "Production": ["Production supervisor"],
        "Relations": ["Relationships Specialist"],
        "Safety & Security": ["Security and safety specialist"],
        "Sales": ["Administrative manager","Consultant","Purchase specialist","Relationships Specialist","Sales executive","Sales representative","Salesman","Supervisor"],
        "Technical support": ["Electrical engineer","Engineer","IT specialist","Mechanical engineer"],
    },
    "Industry sector": {
        "Accounting": ["Accountant"],
        "Administration": ["Administrative manager","Manger assistant"],
        "Engineering": ["Project manager"],
        "HR": ["HR Specialist","Hiring specialist"],
        "Information technology": ["Application specialist"],
        "Marketing": ["Marketing Specialist"],
        "Processes": ["Civil engineer","Data entry operator","Operation and Maintenance Manager (Acting)","Quality Specialist","Warehouse officer"],
        "Production": ["Production supervisor"],
        "Relations": ["Relationships Specialist"],
        "Safety & Security": ["Engineer","Supervisor"],
        "Sales": ["Consultant","Purchase specialist","Supervisor"],
        "Technical support": ["Mechanical engineer"],
    },
    "Law firm": {
        "Legal Affairs": ["Customer services representative","Lawyer"],
    },
    "Media sector": {
        "Administration": ["Administrative manager","Graphic designer","Scribe","Supervisor"],
        "Customers service": ["Receptionist"],
        "HR": ["Hiring specialist"],
        "Processes": ["Graphic designer","Project manager"],
        "Relations": ["Relations manager"],
        "Sales": ["Salesman"],
    },
    "Medical sector": {
        "Accounting": ["Accountant"],
        "Administration": ["Administrative manager","HR Specialist","Manger assistant","Marketing Specialist","Reports Manager","Secretariat","Supervisor"],
        "Customers service": ["Customer services representative","Nurse","Receptionist","Sales representative","Social worker","Supervisor"],
        "HR": ["Coordinator","HR Specialist"],
        "Information technology": ["Application specialist"],
        "Marketing": ["Marketing Specialist"],
        "Medical service": ["Supervisor"],
        "Patient Affairs": ["Data entry operator","Dentist","Doctor","Lab specialist","Nurse","Nutrition specialist","Pharmacist","Radiographer","Receptionist","Supervisor"],
        "Processes": ["Administrative manager","Consultant","Data entry operator","Insurance officer","Operations Supervisor","Sales representative","Supervisor"],
        "Relations": ["Coordinator","Relations manager","Relationships Specialist"],
        "Safety & Security": ["Security and safety specialist"],
        "Sales": ["Sales representative","Salesman"],
        "Technical support": ["IT specialist"],
    },
    "Restaurant sector": {
        "Administration": ["Administrative manager"],
        "Processes": ["Manger assistant"],
    },
    "Tourism sector": {
        "Accounting": ["Accountant","Admin accountant"],
        "Administration": ["Administrative manager","Manger assistant","Supervisor"],
        "Customers service": ["Customer services representative","Receptionist","Supervisor"],
        "HR": ["Hiring specialist","Manger assistant"],
        "Information technology": ["IT specialist"],
        "Relations": ["Relations manager","Relationships Specialist"],
        "Safety & Security": ["Security and safety specialist"],
        "Technical support": ["Supervisor"],
    },
    "Transport sector": {
        "Accounting": ["Accountant"],
        "Administration": ["Administrative manager","Manger assistant","Scribe","Supervisor"],
        "Customers service": ["Customer services representative","Receptionist"],
        "HR": ["Coordinator","HR Specialist"],
        "Information technology": ["IT specialist"],
        "Marketing": ["Marketing Specialist"],
        "Processes": ["Chemical Engineer","Data entry operator","Operations Supervisor","Passenger services assistant","Purchase specialist","Warehouse officer"],
        "Production": ["Production supervisor"],
        "Relations": ["Coordinator","Relations manager","Relationships Specialist"],
        "Safety & Security": ["Security and safety specialist"],
        "Sales": ["Purchase specialist","Sales executive","Sales representative","Salesman"],
        "Technical support": ["Electrical engineer","Engineer"],
        "Training": ["Trainer"],
    },
}

RISK_FIELDS = [
    {
        "id": "total_experience",
        "label": "Total pengalaman kerja",
        "options": [[0, "< 5 tahun"], [1, "5–10 tahun"], [2, "11–15 tahun"], [3, "16+ tahun"]],
        "default": 1,
    },
    {
        "id": "tenure_current_org",
        "label": "Masa kerja di perusahaan ini",
        "options": [[0, "< 5 tahun"], [1, "5–10 tahun"], [2, "11+ tahun"]],
        "default": 0,
    },
    {
        "id": "allowances",
        "label": "Jumlah tunjangan",
        "options": [[i, str(i)] for i in range(5)],
        "default": 1,
    },
    {
        "id": "training_3y",
        "label": "Training 3 tahun terakhir",
        "options": [[0, "Tidak ada"], [1, "1–3 program"], [2, "4–6 program"], [3, "7+ program"]],
        "default": 1,
    },
    {
        "id": "job_opportunities",
        "label": "Merasa ada peluang kerja lain",
        "options": [[0, "Tidak"], [1, "Ya"]],
        "default": 0,
    },
    {
        "id": "job_satisfaction",
        "label": "Kepuasan kerja",
        "options": [[0, "Tidak puas"], [1, "Puas"], [2, "Sangat puas"]],
        "default": 1,
    },
    {
        "id": "emotional_commitment",
        "label": "Komitmen emosional",
        "options": [[0, "Rendah"], [1, "Sedang"], [2, "Tinggi"]],
        "default": 1,
    },
    {
        "id": "job_engagement",
        "label": "Job engagement",
        "options": [[0, "Sulit"], [1, "Sedang"], [2, "Mudah"]],
        "default": 1,
    },
    {
        "id": "work_life_balance",
        "label": "Work-life balance",
        "options": [[0, "Sulit"], [1, "Sedang"], [2, "Mudah"]],
        "default": 1,
    },
    {
        "id": "job_stability",
        "label": "Job stability",
        "options": [[0, "Tidak"], [1, "Ya"]],
        "default": 1,
    },
    {
        "id": "deserved_promotion",
        "label": "Promosi yang pantas",
        "options": [[0, "Tidak"], [1, "Ya"]],
        "default": 0,
    },
    {
        "id": "job_support",
        "label": "Dukungan kerja",
        "options": [[0, "Rendah"], [1, "Sedang"], [2, "Tinggi"]],
        "default": 1,
    },
    {
        "id": "reward_satisfaction",
        "label": "Puas dengan gaji & reward",
        "options": [[0, "Tidak"], [1, "Ya"]],
        "default": 0,
    },
]

RISK_FIELDS.extend(
    {"id": field, "label": cost_model.LABELS[field], "default": "", "categorical": True,
     "options": [[value, value] for value in cost_model.CHOICES[field]]}
    for field in ("Sector", "Department", "JobTitle")
)

if set(field["id"] for field in RISK_FIELDS) != set(cost_model.FEATURES):
    raise RuntimeError("Daftar input risiko tidak cocok dengan fitur model.")

APP_HTML = r"""
<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ "Cost Benefit Simulator" if simulator else "Prediksi Risiko Resign" }} · People Insights</title>
<link rel="stylesheet" href="/static/theme.css">
<script src="/static/motion.js"></script>
<style>
:root{color-scheme:light;--ink:var(--pi-ink);--muted:var(--pi-muted);--line:var(--pi-line);--paper:#fff;--bg:var(--pi-bg);--primary:var(--pi-primary);}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 var(--pi-font)}
.shell{min-height:100vh;display:grid;grid-template-columns:244px minmax(0,1fr)}
aside{position:sticky;top:0;height:100vh;padding:26px 16px;background:var(--pi-surface);border-right:1px solid var(--line);display:flex;flex-direction:column}
.brand{padding:4px 12px 19px}
.nav-button{display:flex;align-items:center;gap:11px;width:100%;margin:3px 0;padding:11px 12px;border:0;border-radius:6px;background:transparent;color:var(--pi-muted);text-align:left;font:inherit;font-weight:650;cursor:pointer}.nav-button:hover{background:var(--pi-soft);color:var(--ink)}.nav-button.active{background:var(--pi-soft);color:var(--pi-primary)}.nav-icon{width:25px;height:25px;display:grid;place-items:center;border-radius:8px;background:var(--pi-surface);font-size:14px}.nav-button.active .nav-icon{background:var(--pi-tint)}
main{min-width:0;padding:30px clamp(18px,4vw,54px) 50px}
.page-heading{margin-bottom:22px;padding:20px 22px;background:var(--pi-soft);border-left:4px solid var(--primary);border-radius:0 8px 8px 0}.page-heading h1{margin:0 0 6px;font:400 clamp(28px,3.6vw,42px)/1.15 var(--pi-heading)}.page-heading p{margin:0;color:var(--muted)}
.workspace{display:grid;grid-template-columns:minmax(0,1.02fr) minmax(370px,.98fr);gap:18px;margin-top:19px;align-items:start}.card{min-width:0;padding:21px;border:1px solid var(--line);border-radius:8px;background:var(--paper)}.card-title{display:flex;align-items:flex-start;justify-content:space-between;gap:10px;margin-bottom:17px}.card-title h2{margin:0;font:400 20px/1.25 var(--pi-heading)}.card-title p{margin:4px 0 0;color:var(--muted);font-size:12px}
.section-title{margin:19px 0 10px;padding-bottom:7px;border-bottom:1px solid var(--line);color:var(--pi-muted);font-size:10px;font-weight:800;letter-spacing:.12em;text-transform:uppercase}.field-grid{display:grid;grid-template-columns:1fr 1fr;gap:11px 12px}.field label{display:block;margin-bottom:5px;color:var(--pi-muted);font-size:11px;font-weight:700}.field input,.field select{width:100%;min-height:39px;padding:8px 10px;border:1px solid var(--pi-line);border-radius:8px;background:var(--pi-surface);color:var(--ink);font:inherit;font-size:12px;outline:none}.field input:focus,.field select:focus{border-color:var(--pi-primary);box-shadow:0 0 0 3px #6e513924}.span2{grid-column:1/-1}.actions{display:flex;gap:9px;margin-top:17px}.btn{min-height:41px;padding:0 15px;border:0;border-radius:9px;font:inherit;font-size:12px;font-weight:750;cursor:pointer}.btn-primary{flex:1;background:var(--primary);color:white;}.btn-primary:hover{background:var(--pi-hover)}.btn-primary:disabled{opacity:.55;cursor:wait}.btn-quiet{background:var(--pi-soft);color:var(--pi-muted)}.btn-quiet:hover{background:var(--pi-tint);color:var(--ink)}.form-status{margin:9px 0 0;color:var(--primary);font-size:12px}.form-status:empty{display:none}.error{min-height:20px;margin-top:9px;color:#242424;font-size:12px}
.empty{padding:50px 16px;text-align:center;color:var(--pi-muted)}.empty b{display:block;margin-bottom:4px;color:var(--pi-muted);font-size:13px}.empty span{font-size:11px}
.result-top{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:13px 14px;border:1px solid var(--pi-line);border-radius:12px;background:var(--pi-bg)}.result-top small{display:block;color:var(--muted);font-size:10px}.result-top strong{font-size:13px}.risk-score{color:var(--pi-primary);font-size:21px!important;letter-spacing:-.04em}.risk-meter{height:7px;margin:12px 1px 17px;overflow:hidden;border-radius:9px;background:var(--pi-soft)}.risk-meter span{display:block;height:100%;border-radius:inherit;background:var(--pi-primary)}.metric-grid{display:grid;grid-template-columns:1fr 1fr;gap:9px}.metric{padding:11px;border:1px solid var(--line);border-radius:10px}.metric small{display:block;color:var(--muted);font-size:10px}.metric b{display:block;margin-top:3px;font-size:13px}.metric em{display:block;color:var(--pi-muted);font-size:10px;font-style:normal}.table-wrap{overflow:auto;margin-top:16px}table{width:100%;border-collapse:collapse;font-size:11px}th{padding:8px 6px;border-bottom:1px solid var(--line);color:var(--pi-muted);text-align:left;font-size:9px;letter-spacing:.06em;text-transform:uppercase}td{padding:10px 6px;border-bottom:1px solid var(--pi-line);vertical-align:top}td strong{display:block}td small{color:var(--muted)}.good{color:#292929;font-weight:800}.bad{color:#363636;font-weight:800}.verdict{margin-top:13px;padding:11px;border:1px solid;border-radius:10px;text-align:center;font-size:12px;font-weight:800}.verdict.go{border-color:#c9c9c9;background:#f3f3f3;color:#242424}.verdict.mid{border-color:#d4d4d4;background:#f7f7f7;color:#414141}.verdict.hold{border-color:#b8b8b8;background:#ededed;color:#242424}.fineprint{margin-top:13px;color:var(--pi-muted);font-size:10px;line-height:1.55}
@media(max-width:1050px){.workspace{grid-template-columns:1fr}.shell{grid-template-columns:210px minmax(0,1fr)}}
@media(max-width:700px){.shell{display:block}aside{position:sticky;z-index:5;top:0;width:100%;height:auto;padding:9px 13px;border-right:0;border-bottom:1px solid var(--line)}.brand{padding:0 2px 8px}.nav-buttons{display:flex;flex-wrap:wrap;gap:5px}.nav-buttons .nav-button{width:auto;flex:1 1 auto}.nav-button{justify-content:center;gap:7px;margin:0;padding:8px;font-size:11px}.nav-icon{width:22px;height:22px}.nav-button.active{flex:1}main{padding:18px 13px 35px}.workspace{gap:12px;margin-top:13px}.card{padding:16px}.field-grid{gap:9px}.metric-grid{gap:7px}}
@media(max-width:420px){.field-grid{grid-template-columns:1fr}.span2{grid-column:auto}.metric b{font-size:11px}}
.prediction-handoff{padding:16px;border:1px solid var(--line);border-radius:8px;background:var(--pi-soft)}
.prediction-handoff p{margin:0 0 12px;color:var(--muted)}
.action-link{display:inline-flex;align-items:center;min-height:41px;padding:0 14px;border-radius:6px;background:var(--primary);color:white;text-decoration:none;font-weight:700}
.action-link:hover{background:var(--pi-hover)}
.handoff-action{margin:16px 0 0}
.source-note{margin:8px 0 0;color:var(--muted);font-size:12px}
#simulation-inputs{border:0;padding:0;margin:0;min-width:0}
#risk-explanation{margin:0 0 5px;font-size:15px}
#risk-factors{list-style:none;margin:10px 0 0;padding:0}
#risk-factors li{display:flex;justify-content:space-between;align-items:baseline;gap:10px;padding:8px 0;border-top:1px solid var(--line)}
.factor-effect{white-space:nowrap;font-size:11px;font-weight:650;color:var(--muted);font-variant-numeric:tabular-nums}
.factor-effect[data-direction="naik"]{color:#292929}
.factor-effect[data-direction="turun"]{color:var(--primary)}

@media (max-width: 700px) {
  .shell > aside { position: static; padding: 11px 13px 8px; }
  .shell > aside > .nav-button { width: fit-content; }
  .nav-buttons .nav-button { justify-content: flex-start; }
  .nav-button, .btn, .action-link { min-height: 44px; }
  .field input, .field select { min-height: 44px; font-size: 16px; }
  .field label { font-size: 13px; }
  .page-heading { padding: 16px; }
  .table-wrap table { min-width: 480px; }
  #result-name, #source-name { overflow-wrap: anywhere; }
}
.scenario-notes{margin-top:16px;padding-top:13px;border-top:1px solid var(--line);font-size:12px;color:var(--muted)}
.scenario-notes h3{margin:0;color:var(--ink);font-size:14px}
.scenario-notes ul{margin:8px 0;padding-left:18px}
.scenario-notes li+li{margin-top:5px}
.scenario-notes p{margin:8px 0 0}
</style>
</head>
<body>
<div class="shell">
<aside>
  <div class="brand"><a class="pi-identity" href="/"><span class="pi-monogram" aria-hidden="true">PI</span><span><span class="pi-name">People Insights</span><span class="pi-team">Human Resources</span></span></a></div>
  <a class="nav-button" href="/" style="text-decoration:none"><span aria-hidden="true">←</span>Kembali ke beranda</a>
  <nav class="nav-buttons" aria-label="Navigasi HR">
    <a class="nav-button{% if not simulator %} active{% endif %}" href="/prediksi-risiko" {% if not simulator %}aria-current="page"{% endif %} style="text-decoration:none">Prediksi Risiko Resign</a>
    <a class="nav-button{% if simulator %} active{% endif %}" href="/simulator-biaya" {% if simulator %}aria-current="page"{% endif %} style="text-decoration:none">Simulator Biaya</a>
    <a class="nav-button" href="/panduan#prediksi" style="text-decoration:none">Panduan</a>
  </nav>
</aside>
<main>
  <header class="page-heading" data-motion-heading>
    {% if simulator %}
    <h1>Cost Benefit Simulator</h1>
    <p>Gunakan hasil Prediksi Risiko Resign untuk membandingkan biaya dan manfaat intervensi retensi.</p>
    {% else %}
    <h1>Prediksi Risiko Resign</h1>
    <p>Isi profil karyawan untuk melihat skor model dan faktor yang paling memengaruhinya.</p>
    {% endif %}
  </header>

  <section id="retention-view">
    <div class="workspace">
      <form class="card" id="retention-form">
        {% if simulator %}
        <div class="card-title"><h2>Kompensasi dan intervensi</h2></div>
        <div class="prediction-handoff" id="prediction-needed">
          <p>Simulasi membutuhkan skor risiko dan profil kompensasi dasar dari hasil prediksi.</p>
          <a class="action-link" href="/prediksi-risiko">Buka Prediksi Risiko Resign</a>
        </div>
        <fieldset id="simulation-inputs" hidden disabled>
        <div class="result-top"><div><small>Skor model dari Prediksi Risiko Resign</small><strong id="source-name"></strong></div><strong class="risk-score" id="source-score"></strong></div>
        <p class="source-note">Skor diteruskan otomatis. <a href="/prediksi-risiko">Buat prediksi baru</a></p>
        {% else %}
        <div class="card-title"><h2>Profil karyawan</h2></div>
        <div class="field-grid">
          <div class="field span2"><label for="nama">Nama / ID karyawan</label><input id="nama" name="nama" type="text" maxlength="60" placeholder="Contoh: Karyawan 001" required></div>
        </div>
        <div class="section-title">Data pekerjaan dan pengalaman</div>
        <div class="field-grid" id="risk-fields"></div>
        {% endif %}
        {% if simulator %}
        <div class="section-title">Asumsi simulasi</div>
        <div class="field-grid">
          <div class="field"><label for="academic_degree">Pendidikan</label><select id="academic_degree"><option value="0">Diploma</option><option value="1" selected>Bachelor</option><option value="2">Master</option><option value="3">PhD</option></select></div>
          <div class="field"><label for="salary_bracket">Gaji bulanan (SAR)</label><select id="salary_bracket">__SALARY_OPTIONS__</select></div>
          <div class="field"><label for="intervention">Jenis intervensi</label><select id="intervention">__INTERVENTION_OPTIONS__</select></div>
          <div class="field"><label for="effectiveness">Asumsi efektivitas</label><select id="effectiveness">__EFFECTIVENESS_OPTIONS__</select></div>
        </div>
        <div class="actions"><button class="btn btn-primary" id="simulate-button">Hitung simulasi</button><button class="btn btn-quiet" type="reset">Reset asumsi</button></div>
        </fieldset>
        {% else %}
        <div class="actions"><button class="btn btn-primary" id="simulate-button">Hitung skor risiko</button><button class="btn btn-quiet" type="reset">Reset</button></div>
        {% endif %}
        {% if simulator %}<p class="form-status" id="simulation-status" role="status"></p>{% endif %}
        <div class="error" id="retention-error" role="status"></div>
      </form>
      <section class="card" aria-live="polite">
        <div class="card-title"><div><h2>{{ "Analisis biaya intervensi" if simulator else "Hasil prediksi risiko resign" }}</h2></div></div>
        <div class="empty" id="retention-empty"><b>{{ "Belum ada simulasi" if simulator else "Belum ada prediksi" }}</b>
          <span>{{ "Hasil akan memuat manfaat bersih dan titik impas untuk tiga skenario." if simulator else "Lengkapi profil untuk melihat skor model dan faktor SHAP." }}</span>
        </div>
        <div id="retention-loading" class="pi-skeleton" hidden>
          <p>{{ "Menghitung simulasi…" if simulator else "Menghitung skor risiko…" }}</p>
          <span class="pi-skeleton-line" aria-hidden="true"></span>
          <span class="pi-skeleton-line" aria-hidden="true"></span>
          <span class="pi-skeleton-line" aria-hidden="true"></span>
          <span class="pi-skeleton-line" aria-hidden="true"></span>
        </div>
        <div id="retention-result" hidden>
          {% if not simulator %}
          <div class="result-top"><div><small>Skor risiko model</small><strong id="result-name"></strong></div><strong class="risk-score" id="result-risk"></strong></div>
          <div class="risk-meter"><span id="risk-meter-fill"></span></div>
          <section class="metric" aria-labelledby="risk-explanation">
            <h3 id="risk-explanation">Faktor utama risiko (SHAP)</h3>
            <small>Lima faktor teratas dari profil yang diisi. Kontribusi ditampilkan dalam satuan log-odds.</small>
            <ul id="risk-factors"></ul>
          </section>
          <p class="fineprint">Skor menggambarkan hasil model berdasarkan data riwayat attrition.</p>
          <p class="handoff-action"><a class="action-link" href="/simulator-biaya">Lanjut ke Cost Benefit Simulator</a></p>
          {% else %}
          <div class="metric-grid">
            <div class="metric"><small>Gaji pokok / bulan</small><b id="result-salary"></b></div>
            <div class="metric"><small>Kompensasi / tahun</small><b id="result-compensation"></b></div>
            <div class="metric"><small>Biaya intervensi</small><b id="result-intervention-cost"></b></div>
            <div class="metric"><small>Efektivitas asumsi</small><b id="result-effectiveness"></b></div>
          </div>
          <div class="table-wrap"><table><thead><tr><th>Skenario</th><th>Biaya keluar</th><th>Hemat</th><th>Net benefit</th><th>Impas</th></tr></thead><tbody id="scenario-rows"></tbody></table></div>
          <div class="verdict" id="result-verdict"></div>
          <section class="scenario-notes" aria-labelledby="scenario-notes-title">
            <h3 id="scenario-notes-title">Arti skenario biaya</h3>
            <ul>
              <li><strong>Konservatif:</strong> perkiraan biaya rendah jika karyawan keluar, sebesar 0,33× kompensasi tahunan.</li>
              <li><strong>Dasar:</strong> perkiraan biaya berdasarkan jenjang peran yang ditaksir dari pendidikan dan pengalaman. Pengalinya ditampilkan di tabel.</li>
              <li><strong>Tinggi:</strong> perkiraan biaya tinggi jika karyawan keluar, sebesar 2× kompensasi tahunan.</li>
            </ul>
            <p>Ketiga skenario memakai skor risiko dan intervensi yang sama. Yang berubah adalah perkiraan biaya jika karyawan keluar.</p>
          </section>
          {% endif %}
        </div>
      </section>
    </div>
  </section>

</main>
</div>
<script>
const predictionKey = "people-insights.prediction";
const form = document.getElementById("retention-form");
const byId = id => document.getElementById(id);
function setLoading(loading) {
  byId("retention-loading").hidden = !loading;
  byId("retention-empty").hidden = loading || !byId("retention-result").hidden;
}

{% if not simulator %}
const riskFields = __RISK_FIELDS__;
const jobOptions = __JOB_OPTIONS__;
function setJobOptions(select, options, prerequisite) {
  const selected = select.value;
  const placeholder = new Option(options.length ? "Tidak diisi" : prerequisite, "", true, true);
  placeholder.disabled = options.length === 0;
  select.replaceChildren(placeholder, ...options.map(value => new Option(value, value)));
  select.disabled = options.length === 0;
  if (options.includes(selected)) select.value = selected;
}
const fieldRoot = document.getElementById("risk-fields");
for (const field of riskFields) {
  const wrapper = document.createElement("div");
  wrapper.className = "field";
  const label = document.createElement("label");
  label.htmlFor = field.id;
  label.textContent = field.categorical ? `${field.label} (opsional)` : field.label;
  const select = document.createElement("select");
  select.id = field.id;
  select.required = !field.categorical;
  if (field.categorical) {
    setJobOptions(select, field.id === "Sector" ? Object.keys(jobOptions) : [],
      field.id === "Department" ? "Pilih sektor terlebih dahulu" : "Pilih departemen terlebih dahulu");
  } else {
    for (const [value, text] of field.options) {
      select.append(new Option(text, value, value === field.default, value === field.default));
    }
  }
  wrapper.append(label, select);
  fieldRoot.append(wrapper);
}

const sector = byId("Sector");
const department = byId("Department");
const jobTitle = byId("JobTitle");
function syncJobOptions() {
  const departments = jobOptions[sector.value] || {};
  setJobOptions(department, Object.keys(departments), "Pilih sektor terlebih dahulu");
  setJobOptions(jobTitle, departments[department.value] || [], "Pilih departemen terlebih dahulu");
}
sector.addEventListener("change", () => {
  department.value = "";
  jobTitle.value = "";
  syncJobOptions();
});
department.addEventListener("change", () => {
  jobTitle.value = "";
  syncJobOptions();
});
window.addEventListener("pageshow", syncJobOptions);
syncJobOptions();

let revision = 0;
function clearPrediction() {
  revision += 1;
  sessionStorage.removeItem(predictionKey);
  byId("retention-result").hidden = true;
  setLoading(false);
  byId("retention-error").textContent = "";
}
form.addEventListener("input", clearPrediction);
form.addEventListener("reset", () => {
  clearPrediction();
  setTimeout(syncJobOptions, 0);
});
form.addEventListener("submit", async event => {
  event.preventDefault();
  clearPrediction();
  const currentRevision = revision;
  const button = byId("simulate-button");
  button.disabled = true;
  setLoading(true);
  const payload = {nama: byId("nama").value.trim()};
  for (const field of riskFields) {
    const value = byId(field.id).value;
    payload[field.id] = field.categorical ? value : Number(value);
  }
  try {
    const response = await fetch("/api/predict", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(payload)});
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Prediksi gagal.");
    if (revision !== currentRevision) return;
    sessionStorage.setItem(predictionKey, JSON.stringify(data));
    byId("retention-empty").hidden = true;
    byId("retention-result").hidden = false;
    byId("result-name").textContent = data.nama;
    byId("result-risk").textContent = `${(data.probabilitas_resign * 100).toFixed(1)}%`;
    byId("risk-meter-fill").style.width = `${data.probabilitas_resign * 100}%`;
    const factors = document.getElementById("risk-factors");
    factors.replaceChildren();
    for (const factor of data.faktor_utama) {
      const item = document.createElement("li");
      const label = document.createElement("span");
      label.textContent = factor.faktor;
      const effect = document.createElement("span");
      effect.className = "factor-effect";
      effect.dataset.direction = factor.arah;
      const sign = factor.kontribusi > 0 ? "+" : "";
      effect.textContent = `${factor.arah} · ${sign}${factor.kontribusi}`;
      item.append(label, effect);
      factors.append(item);
    }
  } catch (error) {
    if (revision === currentRevision) byId("retention-error").textContent = error.message;
  } finally {
    setLoading(false);
    button.disabled = false;
  }
});
{% else %}
window.addEventListener("pageshow", event => {
  if (event.persisted) location.reload();
});
let prediction = null;
try {
  prediction = JSON.parse(sessionStorage.getItem(predictionKey));
} catch (error) {
  byId("retention-error").textContent = "Hasil prediksi tidak dapat dibaca.";
}
if (prediction) {
  byId("prediction-needed").hidden = true;
  byId("simulation-inputs").disabled = false;
  byId("simulation-inputs").hidden = false;
  byId("source-name").textContent = prediction.nama;
  byId("source-score").textContent = `${(prediction.probabilitas_resign * 100).toFixed(1)}%`;
}

function money(value, currency) {
  return `${currency} ${Number(value).toLocaleString(currency === "Rp" ? "id-ID" : "en-US", {maximumFractionDigits: 0})}`;
}
function moneyBoth(value, rate) {
  return `${money(value, "SAR")}<small>${money(value * rate, "Rp")}</small>`;
}
function errorText(id, text) { byId(id).textContent = text; }
let revision = 0;
function clearSimulation() {
  revision += 1;
  byId("retention-result").hidden = true;
  setLoading(false);
  errorText("retention-error", "");
  byId("simulation-status").textContent = "";
}
form.addEventListener("input", clearSimulation);
form.addEventListener("reset", () => {
  clearSimulation();
  byId("simulation-status").textContent = "Asumsi kembali ke nilai awal. Skor prediksi tetap digunakan.";
});
form.addEventListener("submit", async event => {
  event.preventDefault();
  if (!prediction) return;
  clearSimulation();
  const currentRevision = revision;
  const button = byId("simulate-button");
  button.disabled = true;
  setLoading(true);
  button.textContent = "Menghitung…";
  const {nama, probabilitas_resign, allowances, total_experience} = prediction;
  const payload = {prediction: {nama, probabilitas_resign, allowances, total_experience}};
  for (const id of ["academic_degree", "salary_bracket", "intervention", "effectiveness"]) {
    payload[id] = byId(id).value;
  }
  try {
    const response = await fetch("/api/simulate", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(payload)});
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Simulasi gagal.");
    if (revision !== currentRevision) return;
    byId("retention-empty").hidden = true;
    byId("retention-result").hidden = false;
    document.getElementById("result-salary").innerHTML = moneyBoth(data.gaji_pokok_bulanan_estimasi, data.kurs_dipakai);
    document.getElementById("result-compensation").innerHTML = moneyBoth(data.kompensasi_tahunan_estimasi, data.kurs_dipakai);
    document.getElementById("result-intervention-cost").innerHTML = moneyBoth(data.estimasi_biaya_intervensi, data.kurs_dipakai);
    document.getElementById("result-effectiveness").textContent = `${data.efektivitas_asumsi_persen}%`;
    const rows = document.getElementById("scenario-rows");
    rows.replaceChildren();
    for (const scenario of data.skenario) {
      const row = document.createElement("tr");
      const values = [
        [scenario.skenario, `${scenario.pengali}× kompensasi tahunan`],
        [money(scenario.biaya_kehilangan, "SAR"), money(scenario.biaya_kehilangan * data.kurs_dipakai, "Rp")],
        [money(scenario.penghematan_diharapkan, "SAR"), money(scenario.penghematan_diharapkan * data.kurs_dipakai, "Rp")],
        [`${scenario.net_benefit >= 0 ? "+" : "−"}${money(Math.abs(scenario.net_benefit), "SAR")}`, scenario.net_benefit >= 0 ? "Potensi positif" : "Belum impas"],
        [`${scenario.impas_poin_persen} poin`, scenario.impas_relatif_persen === null ? "—" : `${scenario.impas_relatif_persen}% dari skor`]
      ];
      values.forEach(([main, sub], index) => {
        const cell = document.createElement("td");
        if (index === 3) cell.className = scenario.net_benefit >= 0 ? "good" : "bad";
        const strong = document.createElement("strong");
        strong.textContent = main;
        const small = document.createElement("small");
        small.textContent = sub;
        cell.append(strong, small);
        row.append(cell);
      });
      rows.append(row);
    }
    const verdict = document.getElementById("result-verdict");
    verdict.textContent = data.verdict;
    verdict.className = `verdict ${data.verdict_level}`;
  } catch (error) {
    if (revision === currentRevision) errorText("retention-error", error.message || "Simulasi gagal.");
  } finally {
    setLoading(false);
    button.disabled = false;
    button.textContent = "Hitung simulasi";
  }
});

{% endif %}
</script>
</body>
</html>
"""


def _render_app(simulator=False):
    salary_options = "".join(
        f'<option value="{key}"{" selected" if key == 1 else ""}>{item["label"]}</option>'
        for key, item in cost_model.SALARY_BRACKETS.items()
    )
    intervention_options = "".join(
        f'<option value="{key}"{" selected" if key == "raise_10" else ""}>{item["label"]}</option>'
        for key, item in cost_model.INTERVENTION_OPTIONS.items()
    )
    effectiveness_options = "".join(
        f'<option value="{value}"{" selected" if value == 0.25 else ""}>{label}</option>'
        for value, label in cost_model.EFFECTIVENESS_OPTIONS
    )
    html = (
        APP_HTML.replace("__SALARY_OPTIONS__", salary_options)
        .replace("__INTERVENTION_OPTIONS__", intervention_options)
        .replace("__EFFECTIVENESS_OPTIONS__", effectiveness_options)
        .replace("__RISK_FIELDS__", json.dumps(RISK_FIELDS, ensure_ascii=False).replace("<", "\\u003c"))
        .replace("__JOB_OPTIONS__", json.dumps(JOB_OPTIONS).replace("<", "\\u003c"))
    )
    return render_template_string(html, simulator=simulator)


@app.get("/")
def index():
    return send_from_directory(BASE_DIR, "beranda.html")


@app.get("/panduan")
def guide():
    return send_from_directory(BASE_DIR, "panduan.html")


@app.get("/retensi")
@app.get("/prediksi-risiko")
def retention():
    return _render_app()


@app.get("/simulator-biaya")
def simulator():
    return _render_app(simulator=True)


@app.get("/jalur-karier")
def career():
    return send_from_directory(BASE_DIR, "PindahKarir.html")


def validated_profile(payload, *, enforce_job_options=True):
    name = str(payload.get("nama", "")).strip()[:60]
    if not name:
        raise ValueError("Nama atau ID karyawan wajib diisi.")
    profile = cost_model.risk_profile(payload, allow_missing_categories=True)
    for field in RISK_FIELDS:
        if not field.get("categorical") and profile[field["id"]] not in {option[0] for option in field["options"]}:
            raise ValueError("Ada pilihan profil risiko di luar daftar yang tersedia.")
    if enforce_job_options:
        department, job_title = profile["Department"], profile["JobTitle"]
        departments = JOB_OPTIONS.get(profile["Sector"], {})
        if (department and department not in departments) or (job_title and job_title not in departments.get(department, [])):
            raise ValueError("Kombinasi sektor, departemen, dan jabatan tidak sesuai.")
    return name, profile


def predict_profile(payload, *, enforce_job_options=True):
    name, profile = validated_profile(payload, enforce_job_options=enforce_job_options)
    # CatBoost expects strings for categorical features, including unfilled values.
    unfilled_fields = {field for field in cost_model.CAT_COLS if not profile[field]}
    model_profile = {**profile, **dict.fromkeys(unfilled_fields, "__unspecified__")}
    x = pd.DataFrame([model_profile], columns=cost_model.FEATURES)
    factors = cost_model.explain_risk(x, exclude_fields=unfilled_fields)
    return {
        "nama": name,
        "probabilitas_resign": float(cost_model.risk_model.predict_proba(x)[0, 1]),
        "allowances": profile["allowances"],
        "total_experience": profile["total_experience"],
        "faktor_utama": factors,
    }


@app.post("/api/predict")
def predict():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Data prediksi tidak valid."}), 400
    try:
        return jsonify(predict_profile(payload))
    except (KeyError, TypeError, ValueError, OverflowError):
        return jsonify({"error": "Lengkapi profil dengan pilihan yang tersedia."}), 400


@app.post("/api/simulate")
def simulate():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Data simulasi tidak valid."}), 400
    legacy = "prediction" not in payload
    try:
        degree = int(payload["academic_degree"])
        salary = int(payload["salary_bracket"])
        intervention = str(payload["intervention"])
        effectiveness = float(payload["effectiveness"])
        prediction = predict_profile(payload, enforce_job_options=False) if legacy else payload["prediction"]
        if not isinstance(prediction, dict):
            raise ValueError("Hasil prediksi belum tersedia.")
        name = str(prediction["nama"]).strip()[:60]
        probability = float(prediction["probabilitas_resign"])
        allowances = prediction["allowances"]
        experience = prediction["total_experience"]
        if not name or not 0 <= probability <= 1 or allowances not in range(5) or experience not in range(4):
            raise ValueError("Hasil prediksi tidak valid.")
        if not 0 <= degree <= 3 or salary not in cost_model.SALARY_BRACKETS:
            raise ValueError("Pendidikan atau gaji di luar pilihan.")
        if intervention not in cost_model.INTERVENTION_OPTIONS or effectiveness not in dict(cost_model.EFFECTIVENESS_OPTIONS):
            raise ValueError("Intervensi atau efektivitas tidak valid.")
    except (KeyError, TypeError, ValueError, OverflowError):
        return jsonify({"error": "Periksa hasil prediksi dan pilihan simulasi."}), 400

    result = cost_model.calculate_cost_benefit(
        probability, int(allowances), int(experience), degree, salary, intervention, effectiveness,
    )
    result["nama"] = name
    if legacy:
        result["faktor_utama"] = prediction["faktor_utama"]
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=False, port=5002)
