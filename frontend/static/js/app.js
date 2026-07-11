/************************************************
 * Ride Rate IA - Frontend
 * app.js
 ************************************************/

/***************
 * CONFIGURATION
 ***************/
// Le frontend est servi par Flask : on utilise des URLs relatives.
// (fonctionne en local comme en production, sans rien changer).
const API_URL = "";

const REFRESH_MS = 5000;


/*********************
 * VARIABLES GLOBALES
 *********************/
let map = null;
let vehicleMarker = null;
let revenueChart = null;


/*********************
 * INITIALISATION CARTE
 *********************/
function initMap() {
    const mapElement = document.getElementById("map");
    if (!mapElement || typeof L === "undefined") return;

    map = L.map("map").setView([-4.325, 15.322], 13);

    L.tileLayer(
        "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        {
            maxZoom: 19,
            attribution: "&copy; OpenStreetMap",
        }
    ).addTo(map);
}


/*********************
 * MISE A JOUR GPS
 *********************/
function updateMap(gps) {
    if (!map || !gps) return;

    if (gps.latitude === 0 && gps.longitude === 0) {
        return;
    }

    const position = [gps.latitude, gps.longitude];

    if (vehicleMarker) {
        vehicleMarker.setLatLng(position);
    } else {
        vehicleMarker = L.marker(position).addTo(map);
    }

    vehicleMarker.bindPopup(
        `<b>Véhicule IA</b><br>
         Vitesse : ${gps.speed} km/h<br>
         Distance : ${gps.distance_totale_km} km`
    );

    map.panTo(position);
}


/*********************
 * GRAPHIQUE
 *********************/
function initChart() {
    const canvas = document.getElementById("revenueChart");
    if (!canvas || typeof Chart === "undefined") return;

    revenueChart = new Chart(canvas, {
        type: "line",
        data: {
            labels: [],
            datasets: [{
                label: "Tarifs prédits (FC TTC)",
                data: [],
                borderColor: "#0d9488",
                backgroundColor: "rgba(13,148,136,0.15)",
                fill: true,
                tension: 0.4,
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: true } },
            scales: { y: { beginAtZero: false } },
        },
    });
}

function updateChart(history) {
    if (!revenueChart) return;

    const labels = [];
    const data = [];

    history.slice().reverse().forEach(item => {
        labels.push(item.heure + "h");
        data.push(item.tarif);
    });

    revenueChart.data.labels = labels;
    revenueChart.data.datasets[0].data = data;
    revenueChart.update();
}


/*************************
 * PREDICTION IA
 *************************/
function readNumber(id, fallback) {
    const el = document.getElementById(id);
    if (!el) return fallback;
    const value = parseFloat(el.value);
    return Number.isNaN(value) ? fallback : value;
}

function setFieldValue(id, value) {
    const el = document.getElementById(id);
    if (el != null && value != null) el.value = value;
}

async function loadContext() {
    const info = document.getElementById("contexteInfo");
    if (info) info.textContent = "Chargement du contexte…";

    try {
        const response = await fetch(API_URL + "/context");
        const ctx = await response.json();

        setFieldValue("heure", ctx.heure);
        setFieldValue("jour", ctx.jour_semaine);
        setFieldValue("meteo", ctx.meteo);
        setFieldValue("evenement", ctx.evenement);

        if (info) {
            const d = ctx.details || {};
            const ferie = d.jour_ferie ? ` — jour férié : ${d.jour_ferie}` : "";
            const meteoSrc = d.meteo_source === "open-meteo"
                ? `météo temps réel (${d.temperature}°C)`
                : "météo indisponible (valeur par défaut)";
            info.textContent =
                `Contexte du ${d.date} : ${ctx.heure}h, ${meteoSrc}${ferie}.`;
        }
    } catch (error) {
        console.error(error);
        if (info) info.textContent = "Impossible de récupérer le contexte.";
    }
}

async function predictTarif() {
    const resultEl = document.getElementById("resultat");

    try {
        const body = {
            heure: readNumber("heure", 8),
            jour_semaine: readNumber("jour", 1),
            trafic: readNumber("trafic", 5),
            demande: readNumber("demande", 5),
            distance: readNumber("distance", 5),
            carburant: readNumber("carburant", 1),
            prix_carburant: readNumber("prix_carburant", 3000),
            vitesse_moyenne: readNumber("vitesse", 30),
            meteo: (document.getElementById("meteo") || {}).value || "normal",
            evenement: readNumber("evenement", 0),
        };

        const response = await fetch(API_URL + "/predict", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body),
        });

        const result = await response.json();

        if (!response.ok) {
            if (resultEl) resultEl.innerHTML =
                `<span style="color:#dc2626">${result.erreur || "Erreur"}</span>`;
            return;
        }

        const d = result.detail;

        if (resultEl) {
            resultEl.innerHTML = `
                <div style="font-size:26px;font-weight:700">
                    ${d.tarif_ttc.toLocaleString("fr-FR")} FC
                </div>
                <div style="font-size:13px;font-weight:400;color:#334155;margin-top:8px;text-align:left">
                    Tarif de base HT : ${d.tarif_base_ht.toLocaleString("fr-FR")} FC<br>
                    Coefficient dynamique : ×${d.coefficient_total}
                    (${d.coefficients.heure.nom}, ${d.coefficients.meteo.nom})<br>
                    Montant HT : ${d.tarif_ht.toLocaleString("fr-FR")} FC<br>
                    TVA (16 %) : ${d.tva.toLocaleString("fr-FR")} FC<br>
                    <b>Total TTC : ${d.tarif_ttc.toLocaleString("fr-FR")} FC</b>
                </div>`;
        }
    } catch (error) {
        console.error(error);
        if (resultEl) resultEl.innerHTML =
            `<span style="color:#dc2626">Impossible de contacter le serveur.</span>`;
    }
}


/*************************
 * STATUT SERVEUR
 *************************/
async function checkServer() {
    const el = document.getElementById("serverStatus");
    if (!el) return;

    try {
        const response = await fetch(API_URL + "/health");
        const data = await response.json();
        el.textContent = data.status === "ok"
            ? "✅ En ligne — " + data.message
            : "⚠️ Réponse inattendue";
    } catch (error) {
        el.textContent = "❌ Hors ligne";
    }
}


/*************************
 * DASHBOARD
 *************************/
async function loadDashboard() {
    try {
        const response = await fetch(API_URL + "/dashboard");
        const data = await response.json();

        const stats = document.getElementById("stats");
        if (stats && data.kpis) {
            stats.innerHTML = `
                <div><b>Trajets</b><br>${data.kpis.trajets_totaux}</div>
                <div><b>Journalier</b><br>${data.kpis.revenu_journalier.toLocaleString("fr-FR")} FC</div>
                <div><b>Mensuel</b><br>${data.kpis.revenu_mensuel.toLocaleString("fr-FR")} FC</div>
                <div><b>Précision</b><br>${data.kpis.precision_modele}%</div>`;
        }

        if (data.dernier_gps) updateMap(data.dernier_gps);
    } catch (error) {
        console.error(error);
    }
}


/*************************
 * HISTORIQUE
 *************************/
async function loadHistory() {
    try {
        const response = await fetch(API_URL + "/history");
        const history = await response.json();

        const table = document.getElementById("historyTable");
        if (table && Array.isArray(history)) {
            table.innerHTML = "";
            history.forEach(item => {
                const date = new Date(item.created_at)
                    .toLocaleString("fr-FR");
                table.innerHTML += `
                    <tr>
                        <td>${item.id}</td>
                        <td>${item.heure}</td>
                        <td>${item.trafic}</td>
                        <td>${item.demande}</td>
                        <td>${item.distance}</td>
                        <td>${item.tarif.toLocaleString("fr-FR")}</td>
                        <td>${date}</td>
                    </tr>`;
            });

            updateChart(history);
        }
    } catch (error) {
        console.error(error);
    }
}


/*************************
 * GPS
 *************************/
async function loadGPS() {
    try {
        const response = await fetch(API_URL + "/gps");
        const gps = await response.json();

        const element = document.getElementById("gps");
        if (element) {
            element.innerHTML = `
                Latitude : ${gps.latitude}<br>
                Longitude : ${gps.longitude}<br>
                Vitesse : ${gps.speed} km/h<br>
                Distance : ${gps.distance_totale_km} km`;
        }

        updateMap(gps);
    } catch (error) {
        console.error(error);
    }
}


/*************************
 * INITIALISATION PAGE
 *************************/
document.addEventListener("DOMContentLoaded", () => {
    // Page dashboard (présence de la carte).
    if (document.getElementById("map")) {
        initMap();
        initChart();
        checkServer();
        loadDashboard();
        loadHistory();
        loadGPS();

        setInterval(() => {
            loadGPS();
            loadDashboard();
            loadHistory();
        }, REFRESH_MS);
    }
});
