document.addEventListener("DOMContentLoaded", () => {
    const trackingData = Array.isArray(window.initialTrackingData) ? [...window.initialTrackingData] : [];
    if (!trackingData.length) {
        return;
    }

    const statuses = ["On Time", "Delayed", "Arriving", "Departed"];
    const stations = [];
    trackingData.forEach((item) => {
        if (item.currentStation && !stations.includes(item.currentStation)) {
            stations.push(item.currentStation);
        }
        if (item.nextStation && !stations.includes(item.nextStation)) {
            stations.push(item.nextStation);
        }
    });

    function randomDelay(status) {
        if (status === "Delayed") {
            return Math.floor(Math.random() * 25) + 5;
        }
        if (status === "Arriving") {
            return Math.floor(Math.random() * 6);
        }
        return 0;
    }

    function nextStation(currentName) {
        const index = stations.indexOf(currentName);
        if (index === -1 || index === stations.length - 1) {
            return stations[0] || currentName;
        }
        return stations[index + 1];
    }

    function updateCard(item) {
        const card = document.querySelector(`[data-tracking-card][data-id="${item.id}"]`);
        const row = document.querySelector(`[data-tracking-row][data-id="${item.id}"]`);
        if (card) {
            card.querySelector("[data-current]").textContent = item.currentStation || "-";
            card.querySelector("[data-next]").textContent = item.nextStation || "-";
            card.querySelector("[data-status]").textContent = item.status;
            card.querySelector("[data-delay]").textContent = item.delayMinutes;
        }
        if (row) {
            row.querySelector("[data-current]").textContent = item.currentStation || "-";
            row.querySelector("[data-next]").textContent = item.nextStation || "-";
            row.querySelector("[data-status]").textContent = item.status;
            row.querySelector("[data-delay]").textContent = `${item.delayMinutes} min`;
        }
    }

    setInterval(() => {
        // Rotate through realistic train states to simulate movement during the demo.
        trackingData.forEach((item) => {
            const status = statuses[Math.floor(Math.random() * statuses.length)];
            item.status = status;
            item.delayMinutes = randomDelay(status);

            if (status === "Departed" || status === "On Time") {
                item.currentStation = item.nextStation || item.currentStation;
                item.nextStation = nextStation(item.currentStation);
            }

            if (status === "Arriving" && !item.nextStation) {
                item.nextStation = nextStation(item.currentStation);
            }

            updateCard(item);
        });
    }, 5000);
});
