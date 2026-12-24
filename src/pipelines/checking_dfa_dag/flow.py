"""CheckingDfaDag: the machine outside, a DAG inside every state, effects only in post."""
from pipelines.checking_dfa_dag import post, pre
from pipelines.checking_dfa_dag.check_arrows import check_arrows
from pipelines.checking_dfa_dag.check_dags import check_dags
from pipelines.checking_dfa_dag.check_effects import check_effects
from pipelines.checking_dfa_dag.check_machine import check_machine
from pipelines.checking_dfa_dag.check_mediators import check_mediators
from pipelines.checking_dfa_dag.check_places import check_places
from shared.nodes.check_connections import check_connections
from shared.nodes.check_names import check_names
from shared.nodes.check_shortcuts import check_shortcuts
from shared.nodes.check_threads import check_threads
from shared.nodes.check_visuals import check_visuals


def checking_dfa_dag(job, ports):
    project = pre.pre(job)
    names = check_names(project.units, project.config)
    connections = check_connections(project.units, project.config)
    shortcuts = check_shortcuts(project.units, project.config)
    visuals = check_visuals(project.visuals, project.config["visuals"])
    threads = check_threads(project.units, project.one_at_a_time)
    places = check_places(project)
    machine = check_machine(project)
    dags = check_dags(project)
    arrows = check_arrows(project)
    effects = check_effects(project)
    mediators = check_mediators(project)
    return post.post(job, threads, [names, connections, shortcuts, visuals, places, machine, dags, arrows, effects, mediators])
