"""CheckingControllerGateway: one door in, one door out, and one level at a time."""
from pipelines.checking_controller_gateway import post, pre
from pipelines.checking_controller_gateway.check_actions import check_actions
from pipelines.checking_controller_gateway.check_entries import check_entries
from shared.nodes.check_connections import check_connections
from shared.nodes.check_gateway_arrows import check_gateway_arrows
from shared.nodes.check_gateway_doors import check_gateway_doors
from shared.nodes.check_names import check_names
from shared.nodes.check_plans import check_plans
from shared.nodes.check_shortcuts import check_shortcuts
from shared.nodes.check_threads import check_threads
from shared.nodes.check_visuals import check_visuals


def checking_controller_gateway(job, ports):
    project = pre.pre(job)
    names = check_names(project.units, project.config)
    connections = check_connections(project.units, project.config)
    shortcuts = check_shortcuts(project.units, project.config)
    visuals = check_visuals(project.visuals, project.config["visuals"])
    plans = check_plans(project.plans, project.config)
    threads = check_threads(project.units, project.one_at_a_time)
    doors = check_gateway_doors(project)
    arrows = check_gateway_arrows(project)
    actions = check_actions(project)
    entries = check_entries(project)
    return post.post(job, threads, [names, connections, shortcuts, visuals, plans, doors, arrows, actions, entries])
