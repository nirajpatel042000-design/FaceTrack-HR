// ==============================
// Live Clock
// ==============================

function updateClock() {

    const now = new Date();

    const time = document.getElementById("currentTime");
    const date = document.getElementById("currentDate");

    if (time)
        time.textContent = now.toLocaleTimeString([], {
            hour: "2-digit",
            minute: "2-digit",
            second: "2-digit"
        });

    if (date)
        date.textContent = now.toLocaleDateString([], {
            weekday: "long",
            day: "numeric",
            month: "long",
            year: "numeric"
        });

}

updateClock();
setInterval(updateClock, 1000);


// ==============================
// Animated Counter
// ==============================

function animateCounter(element) {

    const target = parseInt(element.dataset.target);

    if (isNaN(target))
        return;

    let current = 0;

    const step = Math.max(1, Math.ceil(target / 40));

    const timer = setInterval(() => {

        current += step;

        if (current >= target) {

            current = target;

            clearInterval(timer);

        }

        element.textContent = current;

    }, 20);

}


// ==============================
// Dashboard Initialization
// ==============================

document.addEventListener("DOMContentLoaded", () => {

    document
        .querySelectorAll(".counter")
        .forEach(animateCounter);

});

// ==============================
// Attendance Chart
// ==============================

document.addEventListener("DOMContentLoaded", () => {

    const canvas = document.getElementById("attendanceChart");

    if (!canvas)
        return;

    const attendance = JSON.parse(canvas.dataset.attendance);

    new Chart(canvas, {

        type: "line",

        data: {

            labels: attendance.map(x => x.date),

            datasets: [{

                label: "Present",

                data: attendance.map(x => x.count),

                borderColor: "#2563eb",

                backgroundColor: "rgba(37,99,235,.12)",

                fill: true,

                tension: .35,

                pointRadius: 4

            }]

        },

        options: {

            responsive: true,

            plugins: {

                legend: {

                    display: false

                }

            },

            scales: {

                y: {

                    beginAtZero: true

                }

            }

        }

    });

});

document.addEventListener("DOMContentLoaded", () => {

    const search = document.getElementById("employeeSearch");

    if (!search) return;

    search.addEventListener("keyup", function () {

        const value = this.value.toLowerCase();

        document.querySelectorAll("#employeeTable tbody tr")
            .forEach(row => {

                row.style.display =
                    row.innerText.toLowerCase().includes(value)
                    ? ""
                    : "none";

            });

    });

});

