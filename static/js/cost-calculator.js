const CostCalculator = {
    defaultValues: {
        capex: {
            server_hardware: { year1: 80000, year5: 400000, year10: 1500000 },
            networking: { year1: 25000, year5: 150000, year10: 500000 },
            storage: { year1: 40000, year5: 200000, year10: 800000 },
            datacenter_setup: { year1: 50000, year5: 300000, year10: 1000000 },
            security_infra: { year1: 20000, year5: 100000, year10: 350000 },
            backup_dr: { year1: 30000, year5: 150000, year10: 500000 },
            software_dev: { year1: 422400, year5: 0, year10: 0 }
        },
        opex: {
            datacenter_rent: { year1: 24000, year5: 180000, year10: 600000 },
            electricity: { year1: 12000, year5: 120000, year10: 480000 },
            bandwidth: { year1: 18000, year5: 180000, year10: 720000 },
            software_licenses: { year1: 24000, year5: 240000, year10: 720000 },
            cloud_services: { year1: 18000, year5: 180000, year10: 600000 },
            maintenance: { year1: 13000, year5: 130000, year10: 430000 },
            security_compliance: { year1: 12000, year5: 120000, year10: 480000 },
            staff: { year1: 120000, year5: 1350000, year10: 3840000 }
        }
    },

    currentValues: null,

    init: function() {
        this.loadFromStorage();
        this.bindEvents();
        this.calculateAll();
    },

    loadFromStorage: function() {
        const saved = localStorage.getItem('qnnex_cost_estimates');
        if (saved) {
            try {
                this.currentValues = JSON.parse(saved);
            } catch (e) {
                this.currentValues = JSON.parse(JSON.stringify(this.defaultValues));
            }
        } else {
            this.currentValues = JSON.parse(JSON.stringify(this.defaultValues));
        }
        this.populateInputs();
    },

    saveToStorage: function() {
        localStorage.setItem('qnnex_cost_estimates', JSON.stringify(this.currentValues));
    },

    populateInputs: function() {
        for (const type of ['capex', 'opex']) {
            for (const category in this.currentValues[type]) {
                for (const year of ['year1', 'year5', 'year10']) {
                    const input = document.querySelector(`input[data-type="${type}"][data-category="${category}"][data-year="${year}"]`);
                    if (input) {
                        input.value = this.currentValues[type][category][year];
                    }
                }
            }
        }
    },

    bindEvents: function() {
        document.querySelectorAll('.cost-input').forEach(input => {
            input.addEventListener('input', (e) => {
                const type = e.target.dataset.type;
                const category = e.target.dataset.category;
                const year = e.target.dataset.year;
                const value = parseFloat(e.target.value) || 0;
                
                if (this.currentValues[type] && this.currentValues[type][category]) {
                    this.currentValues[type][category][year] = value;
                    this.saveToStorage();
                    this.calculateAll();
                }
            });
        });

        const resetBtn = document.getElementById('reset-defaults');
        if (resetBtn) {
            resetBtn.addEventListener('click', () => {
                if (confirm('Reset all values to defaults?')) {
                    this.currentValues = JSON.parse(JSON.stringify(this.defaultValues));
                    this.saveToStorage();
                    this.populateInputs();
                    this.calculateAll();
                }
            });
        }

        const downloadBtn = document.getElementById('download-pdf');
        if (downloadBtn) {
            downloadBtn.addEventListener('click', () => {
                this.downloadPDF();
            });
        }
    },

    calculateAll: function() {
        const capexTotals = { year1: 0, year5: 0, year10: 0 };
        const opexTotals = { year1: 0, year5: 0, year10: 0 };

        for (const category in this.currentValues.capex) {
            for (const year of ['year1', 'year5', 'year10']) {
                capexTotals[year] += this.currentValues.capex[category][year] || 0;
            }
        }

        for (const category in this.currentValues.opex) {
            for (const year of ['year1', 'year5', 'year10']) {
                opexTotals[year] += this.currentValues.opex[category][year] || 0;
            }
        }

        document.getElementById('capex-total-year1').textContent = this.formatCurrency(capexTotals.year1);
        document.getElementById('capex-total-year5').textContent = this.formatCurrency(capexTotals.year5);
        document.getElementById('capex-total-year10').textContent = this.formatCurrency(capexTotals.year10);

        document.getElementById('opex-total-year1').textContent = this.formatCurrency(opexTotals.year1);
        document.getElementById('opex-total-year5').textContent = this.formatCurrency(opexTotals.year5);
        document.getElementById('opex-total-year10').textContent = this.formatCurrency(opexTotals.year10);

        const year1Total = capexTotals.year1 + opexTotals.year1;
        const year5Total = capexTotals.year5 + opexTotals.year5;
        const year10Total = capexTotals.year10 + opexTotals.year10;

        document.getElementById('summary-year1-total').textContent = this.formatCurrency(year1Total);
        document.getElementById('summary-year5-total').textContent = this.formatCurrency(year5Total);
        document.getElementById('summary-year10-total').textContent = this.formatCurrency(year10Total);

        document.getElementById('summary-year1-detail').textContent = 
            `CAPEX: ${this.formatCurrency(capexTotals.year1)} + OPEX: ${this.formatCurrency(opexTotals.year1)}`;
        document.getElementById('summary-year5-detail').textContent = 
            `CAPEX: ${this.formatCurrency(capexTotals.year5)} + OPEX: ${this.formatCurrency(opexTotals.year5)}`;
        document.getElementById('summary-year10-detail').textContent = 
            `CAPEX: ${this.formatCurrency(capexTotals.year10)} + OPEX: ${this.formatCurrency(opexTotals.year10)}`;
    },

    formatCurrency: function(value) {
        return '$' + value.toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 0 });
    },

    downloadPDF: function() {
        const form = document.createElement('form');
        form.method = 'POST';
        form.action = '/generate-cost-pdf';
        
        const input = document.createElement('input');
        input.type = 'hidden';
        input.name = 'cost_data';
        input.value = JSON.stringify(this.currentValues);
        
        form.appendChild(input);
        document.body.appendChild(form);
        form.submit();
        document.body.removeChild(form);
    }
};

document.addEventListener('DOMContentLoaded', function() {
    if (document.getElementById('cost-calculator-form')) {
        CostCalculator.init();
    }
});
