"""CheckingDfaDag: the machine outside, a DAG inside every state, effects only in post."""
from pipelines.checking_dfa_dag import post, pre
from pipelines.checking_dfa_dag.check_effects import check_effects
from pipelines.checking_dfa_dag.check_machine import check_machine
from pipelines.checking_dfa_dag.check_mediators import check_mediators
from shared.nodes.check_connections import check_connections
from shared.nodes.check_dag_arrows import check_dag_arrows
from shared.nodes.check_dag_places import check_dag_places
from shared.nodes.check_dags import check_dags
from shared.nodes.check_names import check_names
from shared.nodes.check_plans import check_plans
from shared.nodes.check_shortcuts import check_shortcuts
from shared.nodes.check_states import check_states
from shared.nodes.check_threads import check_threads
from shared.nodes.check_visuals import check_visuals


def checking_dfa_dag(job, ports):
    project = pre.pre(job)
    names = check_names(project.units, project.config)
    connections = check_connections(project.units, project.config)
    shortcuts = check_shortcuts(project.units, project.config)
    visuals = check_visuals(project.visuals, project.config["visuals"])
    plans = check_plans(project.plans, project.config)
    threads = check_threads(project.units, project.one_at_a_time)
    places = check_dag_places(project)
    states = check_states(project)
    machine = check_machine(project)
    dags = check_dags(project)
    arrows = check_dag_arrows(project)
    effects = check_effects(project)
    mediators = check_mediators(project)
    return post.post(job, threads, [names, connections, shortcuts, visuals, plans, places, states, machine, dags, arrows, effects, mediators])
