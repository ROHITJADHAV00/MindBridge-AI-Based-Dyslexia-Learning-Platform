
document.addEventListener("DOMContentLoaded", function () {

    const navbar = document.getElementById("mainNavbar");
    const navLinks = document.querySelectorAll(
        ".dysco-navbar .nav-link"
    );

    const progressBar = document.getElementById("scrollProgress");
    const backToTop = document.getElementById("backToTop");
    const navbarCollapse = document.getElementById("dyscoNavbar");

    // 1. ACTIVE LINK DETECTION

    const currentPath = window.location.pathname;

    navLinks.forEach(function (link) {

        // links like /#about point inside a page, so they are never "active"
        if (/#.+/.test(link.getAttribute("href") || "")) { return; }

        const linkPath = new URL(link.href).pathname;

        if (linkPath === currentPath) {
            link.classList.add("active");

            const parentDropdown = link.closest(".dropdown");

            if (parentDropdown) {
                parentDropdown.querySelector(".dropdown-toggle")
                    .classList.add("active");
            }
        }

    });

    // 2. SCROLL EFFECT + PROGRESS BAR

    function handleScroll() {

        const scrollTop = window.scrollY;

        if (navbar) {
            navbar.classList.toggle(
                "navbar-scrolled",
                scrollTop > 50
            );
        }

        if (progressBar) {

            const scrollHeight =
                document.documentElement.scrollHeight - window.innerHeight;

            const percentage = scrollHeight > 0
                ? (scrollTop / scrollHeight) * 100
                : 0;

            progressBar.style.width = percentage + "%";
        }

        // Back to top visibility

        if (backToTop) {
            backToTop.classList.toggle(
                "show",
                scrollTop > 300
            );
        }

    }

    window.addEventListener("scroll", handleScroll, {
        passive: true
    });

    handleScroll();

    // 3. BACK TO TOP BUTTON

    if (backToTop) {

        backToTop.addEventListener("click", function () {

            window.scrollTo({
                top: 0,
                behavior: "smooth"
            });

        });

    }

    // 4. MOBILE MENU AUTO CLOSE

    if (navbarCollapse && window.bootstrap) {

        const mobileLinks = navbarCollapse.querySelectorAll(
            ".nav-link:not(.dropdown-toggle)"
        );

        mobileLinks.forEach(function (link) {

            link.addEventListener("click", function () {

                if (window.innerWidth < 992 &&
                    navbarCollapse.classList.contains("show")) {

                    const collapse =
                        bootstrap.Collapse.getOrCreateInstance(
                            navbarCollapse
                        );

                    collapse.hide();
                }

            });

        });

    }

    // 5. RIPPLE EFFECT

    navLinks.forEach(function (link) {

        link.addEventListener("click", function (event) {

            const ripple = document.createElement("span");

            ripple.classList.add("nav-ripple");

            const rect = link.getBoundingClientRect();

            ripple.style.left =
                (event.clientX - rect.left) + "px";

            ripple.style.top =
                (event.clientY - rect.top) + "px";

            link.appendChild(ripple);

            setTimeout(function () {
                ripple.remove();
            }, 600);

        });

    });

    // 6. KEYBOARD ESCAPE

    document.addEventListener("keydown", function (event) {

        if (event.key === "Escape" && navbarCollapse &&
            window.bootstrap) {

            const instance =
                bootstrap.Collapse.getInstance(navbarCollapse);

            if (instance) {
                instance.hide();
            }

        }

    });

    // 7. PREVENT EMPTY DROPDOWN LINK NAVIGATION

    const dropdownToggles = document.querySelectorAll(
        ".dysco-navbar .dropdown-toggle"
    );

    dropdownToggles.forEach(function (toggle) {

        toggle.addEventListener("click", function (event) {
            if (toggle.getAttribute("href") === "#") {
                event.preventDefault();
            }
        });

    });

});