# Teorie řízení

Univerzitní úlohy z klasického, adaptivního a prediktivního řízení — každý regulátor je ověřen v Simulinku. Materiál je rozdělen do dvou podsložek: controllers a identification.

## controllers/

| Skript | Téma |
|---|---|
| `sim_verification_deterministic_digital_pid_z_n_tuning.m` (+ `.slx`) | Diskrétní PID laděný metodou Ziegler-Nichols |
| `sim_verification_self_tuning_digital_pid_ziegler_nichols.m` | Samonastavující se PID — varianta Ziegler-Nichols |
| `sim_verification_self_tuning_digital_pid_pole_placement.m` | Samonastavující se PID — varianta s přiřazením pólů |
| `sim_verification_self_tuning_controller_algebraic_theory.m` | Samonastavující se regulátor z algebraické teorie |
| `sim_verification_marsik_adaptive_controller.m` | Adaptivní regulátor podle Maršíka |
| `predictive_controller_design.m` | Prediktivní regulátor (model-based) |

## identification/

| Skript | Technika |
|---|---|
| `analysis_of_linear_continuous_dynamic_system.m` | Analýza přenosové funkce spojité LTI soustavy |
| `parameterization_of_step_response.m` | Parametrizace přechodové odezvy |
| `parameterization_of_a_dynamic_model_using_batch_and_recursive_least_squares.m` | Běžná a rekurzivní metoda nejmenších čtverců (RLS) |
| `excitation_of_linear_dynamic_system_by_prbs_generator.m` | Buzení PRBS pro identifikaci |
| `calculation_of_impulse_response_using_correlation_analysis.m` (+ `.slx`) | Impulzní odezva z korelační analýzy |
| `statistical_evaluation_of_input_and_output_variables_of_linear_dynamic_system.m` (+ `.slx`) | Statistická analýza vstupů a výstupů |

