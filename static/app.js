class ChatEditor {
    constructor() {
        this.selectedSpaces = new Set();
        this.spaces = [];
        this.isAuthenticated = false;
        this.accessToken = null;
        this.init();
    }

    init() {
        this.bindEvents();
        this.checkAuthStatus();
    }

    bindEvents() {
        document.getElementById('connectBtn').addEventListener('click', () => this.authenticate());
        document.getElementById('logoutBtn').addEventListener('click', () => this.logout());
        document.getElementById('refreshSpaces').addEventListener('click', () => this.loadSpaces());
        document.getElementById('startRenewal').addEventListener('click', () => this.showConfirmModal());
        document.getElementById('confirmRenewal').addEventListener('click', () => this.startRenewalProcess());
        document.getElementById('clearLogBtn').addEventListener('click', () => this.clearLog());
        
        // Filtros de búsqueda
        document.getElementById('searchSpaces').addEventListener('input', () => this.filterSpaces());
        document.getElementById('filterType').addEventListener('change', () => this.filterSpaces());
        
        // Filtros de miembros
        document.getElementById('excludeInactive').addEventListener('change', () => this.updateMemberFilters());
        document.getElementById('onlyCurrentMonitors').addEventListener('change', () => this.updateMemberFilters());
        
        // Event listeners para tipos de renovación
        document.getElementById('fullRenewal').addEventListener('change', () => this.updateRenewalType());
        document.getElementById('cleanMessages').addEventListener('change', () => this.updateRenewalType());
        
        // Event listeners para las nuevas opciones visuales de operación
        document.querySelectorAll('.operation-option').forEach(option => {
            option.addEventListener('click', (e) => {
                const operation = e.currentTarget.dataset.operation;
                const radioInput = e.currentTarget.querySelector('input[type="radio"]');
                
                // Quitar active de todos y agregarlo al seleccionado
                document.querySelectorAll('.operation-option').forEach(opt => opt.classList.remove('active'));
                e.currentTarget.classList.add('active');
                
                // Marcar el radio button correspondiente
                radioInput.checked = true;
                
                // Actualizar el tipo de renovación
                this.updateRenewalType();
            });
        });
        
        // Event listeners para tipos de filtro de fecha
        document.getElementById('deleteBefore').addEventListener('change', () => this.updateDateFilterType());
        document.getElementById('deleteSpecificDay').addEventListener('change', () => this.updateDateFilterType());
        
        // SEGURIDAD: Event listener para limpiar selecciones
        document.getElementById('clearSelectionsBtn').addEventListener('click', () => {
            this.clearAllSelections();
            alert('✅ Todas las selecciones han sido limpiadas por seguridad');
        });
        
        // Inicializar fecha máxima a hoy
        const today = new Date().toISOString().split('T')[0];
        document.getElementById('cleanDate').max = today;
        document.getElementById('cleanDate').value = today;
    }

    async checkAuthStatus() {
        try {
            const response = await fetch('/api/auth/status');
            const data = await response.json();
            
            if (data.authenticated) {
                this.isAuthenticated = true;
                this.accessToken = data.access_token;
                this.showMainPanel();
                await this.loadSpaces();
            }
        } catch (error) {
            console.error('Error checking auth status:', error);
        }
    }

    async authenticate() {
        try {
            const response = await fetch('/api/auth/login');
            const data = await response.json();
            
            if (data.auth_url) {
                window.location.href = data.auth_url;
            }
        } catch (error) {
            console.error('Authentication error:', error);
            this.showAlert('Error de autenticación', 'danger');
        }
    }

    showMainPanel() {
        document.getElementById('authStatus').style.display = 'none';
        document.getElementById('mainPanel').style.display = 'block';
        document.getElementById('logPanel').style.display = 'block';
        
        // Ocultar botón de conectar y mostrar botón de logout
        document.getElementById('connectBtn').style.display = 'none';
        document.getElementById('logoutBtn').style.display = 'inline-block';
    }

    async logout() {
        try {
            const response = await fetch('/api/auth/logout', {
                method: 'POST'
            });
            
            if (response.ok) {
                // Resetear estado de la aplicación
                this.isAuthenticated = false;
                this.accessToken = null;
                this.spaces = [];
                this.selectedSpaces.clear();
                
                // Mostrar panel de autenticación
                document.getElementById('authStatus').style.display = 'block';
                document.getElementById('mainPanel').style.display = 'none';
                document.getElementById('logPanel').style.display = 'none';
                
                // Mostrar botón de conectar y ocultar logout
                document.getElementById('connectBtn').style.display = 'inline-block';
                document.getElementById('logoutBtn').style.display = 'none';
                
                this.log('🔓 Sesión cerrada correctamente');
            } else {
                throw new Error('Error al cerrar sesión');
            }
        } catch (error) {
            console.error('Logout error:', error);
            this.showAlert('Error al cerrar sesión', 'danger');
        }
    }

    async loadSpaces() {
        const loadingEl = document.getElementById('spacesLoading');
        const listEl = document.getElementById('spacesList');
        
        loadingEl.style.display = 'block';
        listEl.innerHTML = '';
        
        try {
            const response = await fetch('/api/spaces');
            const data = await response.json();
            
            if (data.success) {
                this.spaces = data.spaces;
                this.renderSpaces();
                this.updateStats();
            } else {
                throw new Error(data.error);
            }
        } catch (error) {
            console.error('Error loading spaces:', error);
            this.showAlert('Error cargando espacios: ' + error.message, 'danger');
        } finally {
            loadingEl.style.display = 'none';
        }
    }

    renderSpaces() {
        const container = document.getElementById('spacesList');
        container.innerHTML = '';
        
        // SEGURIDAD: Limpiar TODAS las selecciones anteriores al cargar espacios
        this.clearAllSelections();
        
        if (this.spaces.length === 0) {
            container.innerHTML = '<div class="alert alert-info">No se encontraron espacios de chat.</div>';
            return;
        }

        // Aplicar filtros actuales
        this.filterSpaces();
    }

    createSpaceCard(space) {
        const div = document.createElement('div');
        div.className = 'card mb-3 space-card';

        const displayName = space.displayName || space.name || 'Sin nombre';
        const memberCount = space.memberCount || 0;
        const spaceType = space.spaceType || 'ROOM';
        const isThreaded = space.threaded || false;

        // Crear elementos programáticamente para evitar errores de parsing de HTML
        const cardBody = document.createElement('div');
        cardBody.className = 'card-body p-3';

        const statusOverlay = document.createElement('div');
        statusOverlay.className = 'status-overlay';

        const row = document.createElement('div');
        row.className = 'row align-items-center';

        // Columna 1: Checkbox
        const col1 = document.createElement('div');
        col1.className = 'col-1';
        const formCheck = document.createElement('div');
        formCheck.className = 'form-check';
        const checkbox = document.createElement('input');
        checkbox.className = 'form-check-input space-checkbox';
        checkbox.type = 'checkbox';
        checkbox.id = `space-${space.id}`;
        checkbox.dataset.spaceId = space.id;
        formCheck.appendChild(checkbox);
        col1.appendChild(formCheck);

        // Columna 2: Info
        const col2 = document.createElement('div');
        col2.className = 'col-8';
        const dFlex = document.createElement('div');
        dFlex.className = 'd-flex align-items-start';
        const iconComments = document.createElement('i');
        iconComments.className = 'fas fa-comments text-primary me-3 mt-1';
        const infoDiv = document.createElement('div');
        const title = document.createElement('h6');
        title.className = 'card-title mb-1 fw-semibold';
        title.textContent = displayName;
        
        // CORRECCIÓN FINAL: Crear el texto de miembros de forma 100% programática
        const mutedDiv = document.createElement('div');
        mutedDiv.className = 'text-muted small';
        const iconUsers = document.createElement('i');
        iconUsers.className = 'fas fa-users me-1';
        const textNode = document.createTextNode(` ${memberCount} miembros`);
        mutedDiv.appendChild(iconUsers);
        mutedDiv.appendChild(textNode);

        infoDiv.appendChild(title);
        infoDiv.appendChild(mutedDiv);
        dFlex.appendChild(iconComments);
        dFlex.appendChild(infoDiv);
        col2.appendChild(dFlex);

        // Columna 3: Badges
        const col3 = document.createElement('div');
        col3.className = 'col-3 text-end';
        const badgesDiv = document.createElement('div');
        badgesDiv.className = 'd-flex align-items-center justify-content-end gap-2';
        const typeBadge = document.createElement('span');
        typeBadge.className = `badge bg-${spaceType === 'SPACE' ? 'primary' : 'secondary'}`;
        typeBadge.textContent = spaceType;
        badgesDiv.appendChild(typeBadge);
        if (isThreaded) {
            const threadedBadge = document.createElement('span');
            threadedBadge.className = 'badge bg-info';
            threadedBadge.textContent = 'Threaded';
            badgesDiv.appendChild(threadedBadge);
        }
        col3.appendChild(badgesDiv);

        // Ensamblar todo
        row.appendChild(col1);
        row.appendChild(col2);
        row.appendChild(col3);
        cardBody.appendChild(statusOverlay);
        cardBody.appendChild(row);
        div.appendChild(cardBody);

        // Añadir event listener
        checkbox.addEventListener('change', (e) => {
            if (e.target.checked) {
                this.selectedSpaces.add(space.id);
                div.classList.add('selected');
            } else {
                this.selectedSpaces.delete(space.id);
                div.classList.remove('selected');
            }
            this.updateStats();
            this.updateActionPanel();
        });

        return div;
    }

    renderMembers(members) {
        if (!members || members.length === 0) {
            return '<span class="text-muted">Sin miembros disponibles</span>';
        }

        return members.slice(0, 5).map(member => 
            `<span class="badge member-badge bg-light text-dark">${member.member?.displayName || member.displayName || member.name}</span>`
        ).join('') + (members.length > 5 ? `<span class="badge member-badge bg-secondary">+${members.length - 5}</span>` : '');
    }

    formatDate(dateString) {
        if (!dateString) return 'Fecha desconocida';
        return new Date(dateString).toLocaleDateString('es-ES');
    }

    updateStats() {
        const count = this.selectedSpaces.size;
        const countElement = document.getElementById('selectedCount');
        
        // CORRECCIÓN: Asegurar que el contador se actualiza SIEMPRE
        if (countElement) {
            countElement.textContent = count;
            
            // Simplificar el estilo del badge
            if (count > 0) {
                countElement.className = 'badge bg-success';
            } else {
                countElement.className = 'badge bg-secondary';
            }
        }
        
        // VERIFICACIÓN: Sincronizar con checkboxes visibles (puede haber diferencias por filtros)
        const checkedBoxes = document.querySelectorAll('.space-checkbox:checked');
        if (checkedBoxes.length !== count) {
            // CORRECCIÓN SILENCIOSA: Sincronizar el Set con los checkboxes visibles
            this.selectedSpaces.clear();
            checkedBoxes.forEach(checkbox => {
                const spaceId = checkbox.dataset.spaceId;
                if (spaceId) {
                    this.selectedSpaces.add(spaceId);
                }
            });
            
            // Actualizar contador después de sincronización
            const correctedCount = this.selectedSpaces.size;
            if (countElement) {
                countElement.textContent = correctedCount;
                
                // Aplicar el mismo estilo mejorado
                if (correctedCount > 0) {
                    countElement.className = 'badge bg-success';
                } else {
                    countElement.className = 'badge bg-secondary';
                }
            }
        }
    }

    updateActionPanel() {
        const selectedCount = this.selectedSpaces.size;
        const renewBtn = document.getElementById('startRenewal');
        
        // Solo actualizar el botón, no el contador (eso lo hace updateStats)
        if (selectedCount > 0) {
            renewBtn.disabled = false;
        } else {
            renewBtn.disabled = true;
        }
    }

    filterSpaces() {
        const searchTerm = document.getElementById('searchSpaces').value.toLowerCase();
        const filterType = document.getElementById('filterType').value;
        
        const filteredSpaces = this.spaces.filter(space => {
            const matchesSearch = !searchTerm || 
                (space.displayName && space.displayName.toLowerCase().includes(searchTerm)) ||
                (space.name && space.name.toLowerCase().includes(searchTerm));
            
            const matchesType = filterType === 'all' || space.spaceType === filterType;
            
            return matchesSearch && matchesType;
        });
        
        this.renderFilteredSpaces(filteredSpaces);
        this.updateStats();
    }

    renderFilteredSpaces(filteredSpaces) {
        const container = document.getElementById('spacesList');
        container.innerHTML = '';

        if (filteredSpaces.length === 0) {
            container.innerHTML = `
                <div class="text-center text-muted py-4">
                    <i class="fas fa-search fa-2x mb-3"></i>
                    <p>No se encontraron espacios que coincidan con los filtros</p>
                </div>
            `;
            return;
        }
        
        filteredSpaces.forEach(space => {
            const spaceCard = this.createSpaceCard(space);
            container.appendChild(spaceCard);
        });
    }

    updateMemberFilters() {
        // Implementar lógica de filtros cuando se implemente el backend
        const excludeInactive = document.getElementById('excludeInactive').checked;
        const onlyCurrentMonitors = document.getElementById('onlyCurrentMonitors').checked;
        
        this.log(`Filtros actualizados - Excluir inactivos: ${excludeInactive}, Solo monitores: ${onlyCurrentMonitors}`);
    }

    updateRenewalType() {
        const isCleanMessages = document.getElementById('cleanMessages').checked;
        
        const cleanDateConfig = document.getElementById('cleanDateConfig');
        const spaceDatesTable = document.getElementById('spaceDatesTable');
        const renewalButtonText = document.getElementById('renewalButtonText');
        const memberFilters = document.getElementById('memberFiltersSection');
        
        if (isCleanMessages) {
            cleanDateConfig.style.display = 'block';
            spaceDatesTable.style.display = 'block';
            renewalButtonText.textContent = 'Limpiar Mensajes en Espacios Seleccionados';
            if (memberFilters) memberFilters.style.display = 'none'; // Ocultar filtros de miembros
            
            // Detectar fechas automáticamente para espacios seleccionados
            this.detectLatestDatesForSelectedSpaces();
        } else {
            cleanDateConfig.style.display = 'none';
            spaceDatesTable.style.display = 'none';
            renewalButtonText.textContent = 'Renovar Espacios Seleccionados';
            if (memberFilters) memberFilters.style.display = 'block'; // Mostrar filtros de miembros
        }
    }

    updateDateFilterType() {
        const dateLabel = document.getElementById('dateLabel');
        const dateHelp = document.getElementById('dateHelp');
        const warningText = document.getElementById('warningText');
        const cleanDateInput = document.getElementById('cleanDate');
        
        const selectedFilter = document.querySelector('input[name="dateFilterType"]:checked');
        
        if (selectedFilter) {
            const filterType = selectedFilter.value;
            
            if (filterType === 'before') {
                dateLabel.innerHTML = '<i class="fas fa-calendar me-2"></i>Eliminar mensajes anteriores a:';
                dateHelp.innerHTML = '<i class="fas fa-info-circle me-1"></i>Se conservarán los mensajes desde esta fecha en adelante';
                warningText.textContent = 'Una fecha muy reciente eliminará casi todo el historial.';
                
                // Establecer límite máximo como hoy
                const today = new Date().toISOString().split('T')[0];
                cleanDateInput.max = today;
                
                // Valor por defecto: hace una semana
                const lastWeek = new Date();
                lastWeek.setDate(lastWeek.getDate() - 7);
                cleanDateInput.value = lastWeek.toISOString().split('T')[0];
                
            } else if (filterType === 'specificDay') {
                dateLabel.innerHTML = '<i class="fas fa-calendar me-2"></i>Seleccionar día específico:';
                dateHelp.innerHTML = '<i class="fas fa-info-circle me-1"></i>Solo se eliminarán los mensajes de este día exacto';
                warningText.textContent = 'Se eliminarán únicamente los mensajes del día seleccionado.';
                
                // Para día específico, permitir cualquier fecha hasta hoy
                const today = new Date().toISOString().split('T')[0];
                cleanDateInput.max = today;
                
                // Valor por defecto: ayer
                const yesterday = new Date();
                yesterday.setDate(yesterday.getDate() - 1);
                cleanDateInput.value = yesterday.toISOString().split('T')[0];
            }
        }
    }

    showConfirmModal() {
        const selectedCount = this.selectedSpaces.size;
        const isCleanMessages = document.getElementById('cleanMessages').checked;
        
        document.getElementById('confirmCount').textContent = selectedCount;
        
        // Actualizar modal según el tipo de operación
        const modalTitle = document.getElementById('confirmModalTitle');
        const modalList = document.getElementById('confirmModalList');
        const confirmButtonText = document.getElementById('confirmButtonText');
        
        if (isCleanMessages) {
            const cleanDate = document.getElementById('cleanDate').value;
            
            modalTitle.textContent = 'Confirmar Limpieza de Mensajes';
            modalList.innerHTML = `
                <li>Eliminará TODOS los mensajes anteriores al ${cleanDate}</li>
                <li>Los mensajes desde esa fecha se conservarán</li>
                <li>Los miembros y configuración del espacio se mantendrán</li>
                <li>Esta operación NO se puede deshacer</li>
            `;
            confirmButtonText.innerHTML = '<i class="fas fa-broom"></i> Sí, Limpiar Mensajes';
        } else {
            modalTitle.textContent = 'Confirmar Renovación Completa';
            modalList.innerHTML = `
                <li>Creará nuevos espacios con los mismos nombres</li>
                <li>Migrará todos los miembros (o los filtrados si hay filtros activos)</li>
                <li>Eliminará los espacios antiguos permanentemente</li>
                <li>Esta operación NO se puede deshacer</li>
            `;
            confirmButtonText.innerHTML = '<i class="fas fa-magic"></i> Sí, Renovar Espacios';
        }
        
        const modal = new bootstrap.Modal(document.getElementById('confirmModal'));
        modal.show();
    }

    async startRenewalProcess() {
        const modal = bootstrap.Modal.getInstance(document.getElementById('confirmModal'));
        modal.hide();
        
        this.updateStats();
        const selectedSpaceIds = Array.from(this.selectedSpaces);

        if (selectedSpaceIds.length === 0) {
            this.log('❌ ERROR DE SEGURIDAD: No hay espacios seleccionados actualmente.');
            alert('⚠️ ERROR: No hay espacios seleccionados. La operación ha sido cancelada por seguridad.');
            return;
        }

        this.resetSpaceCardStates(selectedSpaceIds);
        
        const isCleanMessages = document.getElementById('cleanMessages').checked;
        
        let requestData = { space_ids: selectedSpaceIds };
        let endpoint = '/api/spaces/renew';
        let actionText = 'renovación';
        
        if (isCleanMessages) {
            // Recoger fechas individuales por espacio o usar fecha global como fallback
            const spaceDates = this.collectSpaceIndividualDates(selectedSpaceIds);
            const globalDate = document.getElementById('cleanDate').value;
            const filterType = document.getElementById('deleteSpecificDay').checked ? 'specificDay' : 'before';
            
            requestData.space_dates = spaceDates;
            requestData.global_date = globalDate; // Fallback para espacios sin fecha individual
            requestData.filter_type = filterType;
            endpoint = '/api/spaces/clean';
            actionText = `limpieza de mensajes`;
            
            this.log(`🗓️ Procesando limpieza con fechas individuales: ${JSON.stringify(spaceDates)}`);
        } else {
            requestData.filters = {
                excludeInactive: document.getElementById('excludeInactive').checked,
                onlyCurrentMonitors: document.getElementById('onlyCurrentMonitors').checked
            };
        }
        
        this.log(`🚀 Iniciando ${actionText} en ${selectedSpaceIds.length} espacios...`);
        
        try {
            const response = await fetch(endpoint, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(requestData)
            });

            const data = await response.json();
            
            if (data.success) {
                this.log(`✅ Proceso de ${actionText} iniciado. Job ID: ${data.job_id}`);
                this.pollJobStatus(data.job_id);
            } else {
                throw new Error(data.error);
            }
        } catch (error) {
            console.error(`Error starting ${actionText}:`, error);
            this.log(`❌ Error iniciando ${actionText}: ${error.message}`);
        }
    }

    async pollJobStatus(jobId) {
        const pollInterval = setInterval(async () => {
            try {
                const response = await fetch(`/api/jobs/${jobId}/status`);
                const data = await response.json();

                if (data.status === 'running' && data.progress && data.progress.spaces) {
                    this.log(`⏳ ${data.progress.overall.message} (${data.progress.overall.current}/${data.progress.overall.total})`);
                    this.updateSpaceCardStates(data.progress.spaces);
                } else if (data.status === 'completed') {
                    clearInterval(pollInterval);
                    this.log(`🎉 Operación completada!`);
                    this.log(`📊 Resultado: ${data.result.summary}`);
                    this.updateSpaceCardStates(data.progress.spaces); // Final update
                    setTimeout(() => this.loadSpaces(), 5000); // Reload all spaces after a delay
                } else if (data.status === 'failed') {
                    clearInterval(pollInterval);
                    this.log(`❌ La operación falló: ${data.error}`);
                    if (data.progress && data.progress.spaces) {
                        this.updateSpaceCardStates(data.progress.spaces);
                    }
                }
            } catch (error) {
                console.error('Error polling job status:', error);
                clearInterval(pollInterval);
            }
        }, 2000);
    }

    resetSpaceCardStates(spaceIds) {
        spaceIds.forEach(spaceId => {
            const card = document.querySelector(`input[data-space-id="${spaceId}"]`).closest('.space-card');
            if (card) {
                card.classList.remove('processing', 'completed', 'failed');
                const overlay = card.querySelector('.status-overlay');
                overlay.innerHTML = '';
            }
        });
    }

    updateSpaceCardStates(spaces) {
        for (const spaceId in spaces) {
            const spaceState = spaces[spaceId];
            const card = document.querySelector(`input[data-space-id="${spaceId}"]`).closest('.space-card');
            if (!card) continue;

            const overlay = card.querySelector('.status-overlay');
            let overlayContent = '';

            card.classList.remove('processing', 'completed', 'failed');

            switch (spaceState.status) {
                case 'running':
                    card.classList.add('processing');
                    overlayContent = `
                        <div class="spinner-border text-primary" role="status"></div>
                        <div class="status-message">${spaceState.message}</div>
                    `;
                    break;
                case 'completed':
                    card.classList.add('completed');
                    overlayContent = `
                        <i class="fas fa-check-circle text-success"></i>
                        <div class="status-message">${spaceState.message}</div>
                    `;
                    break;
                case 'failed':
                    card.classList.add('failed');
                    overlayContent = `
                        <i class="fas fa-times-circle text-danger"></i>
                        <div class="status-message text-danger">${spaceState.message}</div>
                    `;
                    break;
            }
            overlay.innerHTML = overlayContent;
        }
    }

    async debugSpaceMessages(spaceId, spaceName) {
        try {
            this.log(`🔍 Debuggeando mensajes en: ${spaceName}`);
            
            const response = await fetch(`/api/debug/messages/${spaceId}`);
            const data = await response.json();
            
            if (data.success) {
                this.log(`📊 Mensajes encontrados: ${data.debug.total_messages}`);
                
                // Show date range if available
                if (data.debug.date_range && data.debug.date_range.oldest) {
                    this.log(`📅 Rango de fechas: ${data.debug.date_range.oldest} a ${data.debug.date_range.newest}`);
                }
                
                if (data.debug.messages.length > 0) {
                    this.log(`📝 Primeros mensajes encontrados:`);
                    data.debug.messages.slice(0, 5).forEach((msg, i) => {
                        this.log(`  ${i+1}. ${msg.createTime} - ${msg.sender}: ${msg.text}`);
                    });
                    
                    // Show last few messages too
                    if (data.debug.messages.length > 5) {
                        this.log(`📝 Últimos mensajes encontrados:`);
                        data.debug.messages.slice(-3).forEach((msg, i) => {
                            this.log(`  ${msg.createTime} - ${msg.sender}: ${msg.text}`);
                        });
                    }
                } else {
                    this.log(`❌ No se encontraron mensajes en este espacio`);
                }
            } else {
                this.log(`❌ Error: ${data.error}`);
            }
        } catch (error) {
            this.log(`❌ Error debuggeando: ${error.message}`);
        }
    }

    log(message) {
        const logEl = document.getElementById('operationLog');
        const timestamp = new Date().toLocaleTimeString('es-ES');
        const logMessage = `[${timestamp}] ${message}\n`;
        
        logEl.textContent += logMessage;
        logEl.scrollTop = logEl.scrollHeight;
    }

    clearLog() {
        const logEl = document.getElementById('operationLog');
        logEl.textContent = 'Log limpiado...\n';
    }

    showAlert(message, type = 'info') {
        const alertDiv = document.createElement('div');
        alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
        alertDiv.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        document.querySelector('.container').prepend(alertDiv);
        
        setTimeout(() => {
            alertDiv.remove();
        }, 5000);
    }

    // NUEVA FUNCIÓN: Limpiar completamente el estado
    clearAllSelections() {
        this.log(`🧹 LIMPIEZA TOTAL: Eliminando todas las selecciones previas`);
        
        // Limpiar el Set interno
        this.selectedSpaces.clear();
        
        // Limpiar visualmente todos los checkboxes
        const allCheckboxes = document.querySelectorAll('.space-checkbox');
        allCheckboxes.forEach(checkbox => {
            checkbox.checked = false;
            checkbox.closest('.card').classList.remove('selected');
        });
        
        // Actualizar estadísticas
        this.updateStats();
        this.updateActionPanel();
        
        this.log(`✅ Estado limpiado: ${this.selectedSpaces.size} espacios seleccionados`);
    }

    async detectLatestDatesForSelectedSpaces() {
        if (this.selectedSpaces.size === 0) {
            this.log(`ℹ️ No hay espacios seleccionados para detectar fechas`);
            return;
        }

        this.log(`🔍 Detectando fechas más recientes para ${this.selectedSpaces.size} espacios...`);
        
        const tableBody = document.getElementById('spaceDatesTableBody');
        tableBody.innerHTML = ''; // Limpiar tabla

        let detectedCount = 0;
        
        for (const spaceId of this.selectedSpaces) {
            // Intentar buscar por varios formatos posibles
            let space = this.spaces.find(s => s.name === spaceId);
            if (!space) {
                space = this.spaces.find(s => s.name === `spaces/${spaceId}`);
            }
            if (!space) {
                space = this.spaces.find(s => s.name && s.name.includes(spaceId));
            }
            
            if (!space) {
                continue;
            }

            try {
                // Mostrar fila de carga
                const loadingRow = this.createSpaceDateRow(space, null, true);
                tableBody.appendChild(loadingRow);

                // Obtener fecha del último mensaje
                const url = `/api/spaces/${encodeURIComponent(spaceId)}/latest-message-date`;
                const response = await fetch(url);
                const data = await response.json();

                // Remover fila de carga de forma segura
                if (loadingRow.parentNode) {
                    loadingRow.parentNode.removeChild(loadingRow);
                }

                if (data.success) {
                    detectedCount++;
                    const dateRow = this.createSpaceDateRow(space, data.latest_date, false);
                    tableBody.appendChild(dateRow);
                    
                    this.log(`📅 ${space.displayName}: último mensaje ${data.latest_date || 'sin mensajes'}`);
                } else {
                    const errorRow = this.createSpaceDateRow(space, null, false, data.error);
                    tableBody.appendChild(errorRow);
                    this.log(`❌ Error detectando fecha para ${space.displayName}: ${data.error}`);
                }
                
            } catch (error) {
                this.log(`❌ Error detectando fecha para ${space.displayName}: ${error}`);
                const errorRow = this.createSpaceDateRow(space, null, false, error.message);
                
                // Remover fila de carga de forma segura si existe
                const existingLoadingRow = tableBody.querySelector('.loading');
                if (existingLoadingRow && existingLoadingRow.parentNode) {
                    existingLoadingRow.parentNode.removeChild(existingLoadingRow);
                }
                
                tableBody.appendChild(errorRow);
            }
        }

        this.log(`✅ Detección completada: ${detectedCount} fechas detectadas`);
    }

    createSpaceDateRow(space, latestDate, isLoading, error = null) {
        const row = document.createElement('tr');
        if (isLoading) row.classList.add('loading');

        if (error) {
            row.innerHTML = `
                <td><i class="fas fa-comments me-1"></i> ${space.displayName}</td>
                <td colspan="3" class="text-danger">
                    <i class="fas fa-exclamation-triangle me-1"></i> Error: ${error}
                </td>
            `;
        } else if (isLoading) {
            row.innerHTML = `
                <td><i class="fas fa-comments me-1"></i> ${space.displayName}</td>
                <td colspan="3" class="text-center">
                    <div class="spinner-border spinner-border-sm me-2" role="status"></div>
                    Detectando fecha...
                </td>
            `;
        } else {
            const displayDate = latestDate || 'Sin mensajes';
            const suggestedDate = latestDate || new Date().toISOString().split('T')[0];
            
            row.innerHTML = `
                <td><i class="fas fa-comments me-1"></i> ${space.displayName}</td>
                <td>
                    ${latestDate ? `<span class="badge bg-success">${latestDate}</span>` : '<span class="badge bg-secondary">Sin mensajes</span>'}
                </td>
                <td>
                    <input type="date" class="form-control form-control-sm space-date-input" 
                           value="${suggestedDate}" data-space-id="${space.name}"
                           max="${new Date().toISOString().split('T')[0]}">
                </td>
                <td>
                    <button class="btn btn-outline-primary btn-sm" onclick="chatEditor.applyDateToAll('${suggestedDate}')">
                        <i class="fas fa-copy me-1"></i> Usar para todos
                    </button>
                </td>
            `;
        }

        return row;
    }

    applyDateToAll(date) {
        const dateInputs = document.querySelectorAll('.space-date-input');
        dateInputs.forEach(input => input.value = date);
        
        this.log(`📅 Fecha ${date} aplicada a todos los espacios`);
        
        // También actualizar el campo global
        const globalDateInput = document.getElementById('cleanDate');
        if (globalDateInput) {
            globalDateInput.value = date;
        }
    }

    collectSpaceIndividualDates(selectedSpaceIds) {
        const spaceDates = {};
        const dateInputs = document.querySelectorAll('.space-date-input');
        
        dateInputs.forEach(input => {
            const spaceId = input.dataset.spaceId;
            const date = input.value;
            
            // Solo incluir si el espacio está en los seleccionados y tiene fecha
            if (selectedSpaceIds.includes(spaceId) && date) {
                spaceDates[spaceId] = date;
            }
        });
        
        this.log(`📋 Fechas recolectadas: ${Object.keys(spaceDates).length} espacios con fechas individuales`);
        return spaceDates;
    }
}


// Initialize the application when DOM is loaded
let chatEditor;
document.addEventListener('DOMContentLoaded', () => {
    chatEditor = new ChatEditor();
});

// Handle OAuth callback
const urlParams = new URLSearchParams(window.location.search);
if (urlParams.get('code')) {
    fetch('/api/auth/callback' + window.location.search, {
        method: 'POST'
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            window.location.href = '/';
        } else {
            console.error('OAuth callback error:', data.error);
        }
    })
    .catch(error => {
        console.error('OAuth callback error:', error);
    });
}