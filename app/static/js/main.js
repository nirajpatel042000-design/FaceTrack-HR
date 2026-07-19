document.addEventListener("DOMContentLoaded", () => {

    const canvas = document.getElementById(
        "attendanceChart"
    );

    if (!canvas) {

        return;

    }

    const attendanceData = JSON.parse(

        canvas.dataset.attendance

    );


    new Chart(canvas, {

        type: "bar",

        data: {

            labels: attendanceData.map(

                item => item.date

            ),

            datasets: [

                {

                    label: "Attendance",

                    data: attendanceData.map(

                        item => item.count

                    )

                }

            ]

        },

        options: {

            responsive: true,

            scales: {

                y: {

                    beginAtZero: true,

                    ticks: {

                        stepSize: 1

                    }

                }

            }

        }

    });

});