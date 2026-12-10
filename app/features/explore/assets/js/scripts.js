// The whole file is inert outside /explore: the asset registry serves it on
// every page, so each entry point checks for the search form first.
function on_explore_page() {
    return document.getElementById('filters') !== null;
}

function escapeHtml(value) {
    if (value === null || value === undefined) {
        return '';
    }
    return String(value)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function escapeJsSingleQuoted(value) {
    if (value === null || value === undefined) {
        return '';
    }
    return String(value).replace(/\\/g, '\\\\').replace(/'/g, "\\'");
}

document.addEventListener('DOMContentLoaded', () => {
    if (!on_explore_page()) return;
    send_query();
});

function send_query() {

    console.log("send query...")

    document.getElementById('results').innerHTML = '';
    document.getElementById("results_not_found").style.display = "none";
    console.log("hide not found icon");

    const filters = document.querySelectorAll('#filters input, #filters select, #filters [type="radio"]');

    // Sequencing guard: each new query supersedes the previous one, so the
    // in-flight request is aborted before a new one starts. Only the latest
    // response can repaint the result list.
    let inFlightController = null;

    filters.forEach(filter => {
        // Selects and radios do not fire "input" on every browser (Chrome only
        // fires "change" for a programmatic option click), so both events run
        // the search. When a control fires both, the abort guard collapses
        // them into a single repaint.
        ['input', 'change'].forEach(eventType => filter.addEventListener(eventType, () => {
            const csrfToken = document.getElementById('csrf_token').value;
            const datasetTypeEl = document.querySelector('#dataset_type');
            const genreEl = document.querySelector('#genre');
            const minYearEl = document.querySelector('#min_year');
            const maxYearEl = document.querySelector('#max_year');
            const minRatingEl = document.querySelector('#min_rating');

            const searchCriteria = {
                csrf_token: csrfToken,
                query: document.querySelector('#query').value,
                publication_type: document.querySelector('#publication_type').value,
                dataset_type: datasetTypeEl ? datasetTypeEl.value : 'any',
                genre: genreEl ? genreEl.value : '',
                min_year: minYearEl ? minYearEl.value : '',
                max_year: maxYearEl ? maxYearEl.value : '',
                min_rating: minRatingEl ? minRatingEl.value : '',
                sorting: document.querySelector('[name="sorting"]:checked').value,
            };

            console.log(document.querySelector('#publication_type').value);

            if (inFlightController !== null) {
                inFlightController.abort();
            }
            inFlightController = new AbortController();

            fetch('/explore', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(searchCriteria),
                signal: inFlightController.signal,
            })
                .then(response => response.json())
                .then(data => {

                    console.log(data);
                    document.getElementById('results').innerHTML = '';

                    // results counter
                    const resultCount = data.length;
                    const resultText = resultCount === 1 ? 'dataset' : 'datasets';
                    document.getElementById('results_number').textContent = `${resultCount} ${resultText} found`;

                    if (resultCount === 0) {
                        console.log("show not found icon");
                        document.getElementById("results_not_found").style.display = "block";
                    } else {
                        document.getElementById("results_not_found").style.display = "none";
                    }


                    data.forEach(dataset => {
                        let card = document.createElement('div');
                        card.className = 'col-12';
                        const isFilm = dataset.dataset_type === 'film';
                        const typeBadge = isFilm
                            ? '<span class="badge bg-info me-1">Film-Hub</span>'
                            : '<span class="badge bg-secondary me-1">UVL</span>';

                        let filmMetadataHtml = '';
                        if (isFilm) {
                            const yearRange = (dataset.min_year != null && dataset.max_year != null)
                                ? `${escapeHtml(dataset.min_year)} - ${escapeHtml(dataset.max_year)}`
                                : 'N/A';
                            const avgRating = (dataset.avg_rating !== null && dataset.avg_rating !== undefined)
                                ? `${Number(dataset.avg_rating).toFixed(2)} / 10`
                                : 'N/A';
                            const primaryGenre = dataset.primary_genre ? escapeHtml(dataset.primary_genre) : 'N/A';
                            const totalMovies = dataset.total_movies != null ? dataset.total_movies : 0;

                            filmMetadataHtml = `
                                <div class="row mb-2">
                                    <div class="col-md-4 col-12">
                                        <span class="text-secondary">
                                            Cinema metrics
                                        </span>
                                    </div>
                                    <div class="col-md-8 col-12">
                                        <span class="badge bg-light text-dark border me-1">Genre: ${primaryGenre}</span>
                                        <span class="badge bg-light text-dark border me-1">Years: ${yearRange}</span>
                                        <span class="badge bg-light text-dark border me-1">Rating: ${avgRating}</span>
                                        <span class="badge bg-light text-dark border">Movies: ${escapeHtml(totalMovies)}</span>
                                    </div>
                                </div>
                            `;
                        }

                        card.innerHTML = `
                            <div class="card">
                                <div class="card-body">
                                    <div class="d-flex align-items-center justify-content-between">
                                        <h3><a href="${escapeHtml(dataset.url)}">${escapeHtml(dataset.title)}</a></h3>
                                        <div>
                                            ${typeBadge}
                                            <span class="badge bg-primary" style="cursor: pointer;" onclick="set_publication_type_as_query('${escapeHtml(escapeJsSingleQuoted(dataset.publication_type))}')">${escapeHtml(dataset.publication_type)}</span>
                                        </div>
                                    </div>
                                    <p class="text-secondary">${formatDate(dataset.created_at)}</p>

                                    <div class="row mb-2">

                                        <div class="col-md-4 col-12">
                                            <span class=" text-secondary">
                                                Description
                                            </span>
                                        </div>
                                        <div class="col-md-8 col-12">
                                            <p class="card-text">${escapeHtml(dataset.description)}</p>
                                        </div>

                                    </div>

                                    ${filmMetadataHtml}

                                    <div class="row mb-2">

                                        <div class="col-md-4 col-12">
                                            <span class=" text-secondary">
                                                Authors
                                            </span>
                                        </div>
                                        <div class="col-md-8 col-12">
                                            ${dataset.authors.map(author => `
                                                <p class="p-0 m-0">${escapeHtml(author.name)}${author.affiliation ? ` (${escapeHtml(author.affiliation)})` : ''}${author.orcid ? ` (${escapeHtml(author.orcid)})` : ''}</p>
                                            `).join('')}
                                        </div>

                                    </div>

                                    <div class="row mb-2">

                                        <div class="col-md-4 col-12">
                                            <span class=" text-secondary">
                                                Tags
                                            </span>
                                        </div>
                                        <div class="col-md-8 col-12">
                                            ${dataset.tags.map(tag => `<span class="badge bg-primary me-1" style="cursor: pointer;" onclick="set_tag_as_query('${escapeHtml(escapeJsSingleQuoted(tag))}')">${escapeHtml(tag)}</span>`).join('')}
                                        </div>

                                    </div>

                                    <div class="row">

                                        <div class="col-md-4 col-12">

                                        </div>
                                        <div class="col-md-8 col-12">
                                            <a href="${escapeHtml(dataset.url)}" class="btn btn-outline-primary btn-sm" id="search" style="border-radius: 5px;">
                                                View dataset
                                            </a>
                                            <a href="/dataset/download/${escapeHtml(dataset.id)}" class="btn btn-outline-primary btn-sm" id="search" style="border-radius: 5px;">
                                                Download (${escapeHtml(dataset.total_size_in_human_format)})
                                            </a>
                                        </div>


                                    </div>

                                </div>
                            </div>
                        `;

                        document.getElementById('results').appendChild(card);
                    });
                })
                .catch(error => {
                    // Aborted requests are superseded queries, not failures.
                    if (error.name !== 'AbortError') {
                        throw error;
                    }
                });
        }));
    });
}

function formatDate(dateString) {
    const options = {day: 'numeric', month: 'long', year: 'numeric', hour: 'numeric', minute: 'numeric'};
    const date = new Date(dateString);
    return date.toLocaleString('en-US', options);
}

function set_tag_as_query(tagName) {
    const queryInput = document.getElementById('query');
    queryInput.value = tagName.trim();
    queryInput.dispatchEvent(new Event('input', {bubbles: true}));
}

function set_publication_type_as_query(publicationType) {
    const publicationTypeSelect = document.getElementById('publication_type');
    for (let i = 0; i < publicationTypeSelect.options.length; i++) {
        if (publicationTypeSelect.options[i].text === publicationType.trim()) {
            // Set the value of the select to the value of the matching option
            publicationTypeSelect.value = publicationTypeSelect.options[i].value;
            break;
        }
    }
    publicationTypeSelect.dispatchEvent(new Event('input', {bubbles: true}));
}

// Guarded: the asset registry serves every feature's script on every page, so
// this file also loads where the explore form does not exist.
if (document.getElementById('clear-filters')) {
    document.getElementById('clear-filters').addEventListener('click', clearFilters);
}

function clearFilters() {

    // Reset the search query
    let queryInput = document.querySelector('#query');
    queryInput.value = "";

    // Reset the publication type to its default value
    let publicationTypeSelect = document.querySelector('#publication_type');
    publicationTypeSelect.value = "any";

    // Reset dataset type and cinema filters
    let datasetTypeSelect = document.querySelector('#dataset_type');
    if (datasetTypeSelect) {
        datasetTypeSelect.value = "any";
    }
    ['#genre', '#min_year', '#max_year', '#min_rating'].forEach(selector => {
        let field = document.querySelector(selector);
        if (field) {
            field.value = "";
        }
    });

    // Reset the sorting option
    let sortingOptions = document.querySelectorAll('[name="sorting"]');
    sortingOptions.forEach(option => {
        option.checked = option.value == "newest";
    });

    // Perform a new search with the reset filters
    queryInput.dispatchEvent(new Event('input', {bubbles: true}));
}

document.addEventListener('DOMContentLoaded', () => {

    if (!on_explore_page()) return;

    let urlParams = new URLSearchParams(window.location.search);
    let queryParam = urlParams.get('query');

    if (queryParam && queryParam.trim() !== '') {

        const queryInput = document.getElementById('query');
        queryInput.value = queryParam
        queryInput.dispatchEvent(new Event('input', {bubbles: true}));
        console.log("throw event");

    } else {
        const queryInput = document.getElementById('query');
        queryInput.dispatchEvent(new Event('input', {bubbles: true}));
    }
});
