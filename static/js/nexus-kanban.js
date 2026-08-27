/**
 * Nexus ERP Suite - Native HTML5 Drag & Drop Kanban Engine
 */

const NexusKanban = {
    init() {
        const cards = document.querySelectorAll('.kanban-card');
        const containers = document.querySelectorAll('.kanban-cards-container');

        cards.forEach(card => {
            card.setAttribute('draggable', 'true');
            card.addEventListener('dragstart', () => {
                card.classList.add('dragging');
            });
            card.addEventListener('dragend', () => {
                card.classList.remove('dragging');
            });
        });

        containers.forEach(container => {
            container.addEventListener('dragover', e => {
                e.preventDefault();
                const afterElement = NexusKanban.getDragAfterElement(container, e.clientY);
                const draggable = document.querySelector('.dragging');
                if (!draggable) return;

                if (afterElement == null) {
                    container.appendChild(draggable);
                } else {
                    container.insertBefore(draggable, afterElement);
                }
            });

            container.addEventListener('drop', e => {
                const draggable = document.querySelector('.dragging');
                if (!draggable) return;
                const column = container.closest('.kanban-column');
                const newStatus = column ? column.getAttribute('data-status') : null;
                const itemId = draggable.getAttribute('data-item-id');
                const updateUrl = draggable.getAttribute('data-update-url');

                if (updateUrl && newStatus && itemId) {
                    // Send AJAX post to update status
                    const csrfToken = NexusKanban.getCsrfToken();
                    const formData = new FormData();
                    formData.append('status', newStatus);

                    fetch(updateUrl, {
                        method: 'POST',
                        headers: {
                            'X-CSRFToken': csrfToken
                        },
                        body: formData
                    }).then(res => {
                        if (res.ok) {
                            console.log(`Item ${itemId} updated to status ${newStatus}`);
                        }
                    }).catch(err => console.error("Kanban update error:", err));
                }
            });
        });
    },

    getDragAfterElement(container, y) {
        const draggableElements = [...container.querySelectorAll('.kanban-card:not(.dragging)')];

        return draggableElements.reduce((closest, child) => {
            const box = child.getBoundingClientRect();
            const offset = y - box.top - box.height / 2;
            if (offset < 0 && offset > closest.offset) {
                return { offset: offset, element: child };
            } else {
                return closest;
            }
        }, { offset: Number.NEGATIVE_INFINITY }).element;
    },

    getCsrfToken() {
        const cookieValue = document.cookie
            .split('; ')
            .find(row => row.startsWith('csrftoken='))
            ?.split('=')[1];
        return cookieValue || '';
    }
};

document.addEventListener('DOMContentLoaded', () => {
    NexusKanban.init();
});
