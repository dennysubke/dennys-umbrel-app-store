// SPDX-License-Identifier: GPL-3.0-only
package main

import "strings"

type object = map[string]any

const compose = "com.docker.compose.project com.docker.compose.service com.docker.compose.container-number com.docker.compose.network com.docker.compose.volume"

func obj(v any) object { m, _ := v.(object); return m }
func pick(v any, keys string) object {
	m := obj(v)
	out := object{}
	for _, k := range strings.Fields(keys) {
		if x, ok := m[k]; ok {
			out[k] = x
		}
	}
	return out
}
func rows(v any, f func(object) object) []object {
	items, _ := v.([]any)
	out := make([]object, 0, len(items))
	for _, item := range items {
		out = append(out, f(obj(item)))
	}
	return out
}
func named(v any, keys string) object {
	out := object{}
	for name, item := range obj(v) {
		out[name] = pick(item, keys)
	}
	return out
}
func withLabels(m object, fields string) object {
	out := pick(m, fields)
	out["Labels"] = pick(m["Labels"], compose)
	return out
}
func volumes(m object) object { return withLabels(m, "Name Driver CreatedAt Scope") }
func networks(m object) object {
	out := withLabels(m, "Id Name Created Scope Driver EnableIPv4 EnableIPv6 Internal Attachable Ingress")
	out["Containers"] = named(m["Containers"], "Name EndpointID MacAddress IPv4Address IPv6Address")
	ipam := obj(m["IPAM"])
	out["IPAM"] = object{"Driver": ipam["Driver"], "Config": rows(ipam["Config"], func(i object) object { return pick(i, "Subnet IPRange Gateway") })}
	return out
}
func containers(m object) object {
	out := withLabels(m, "Id Names Name Image ImageID Created Ports Status RestartCount Platform")
	if state, ok := m["State"].(string); ok {
		out["State"] = state
	} else {
		s := pick(m["State"], "Status Running Paused Restarting OOMKilled Dead ExitCode StartedAt FinishedAt")
		if h := obj(m["State"])["Health"]; h != nil {
			s["Health"] = pick(h, "Status FailingStreak")
		}
		out["State"] = s
	}
	if h := m["Health"]; h != nil {
		out["Health"] = pick(h, "Status FailingStreak")
	}
	if cfg := obj(m["Config"]); cfg != nil {
		out["Config"] = withLabels(cfg, "Tty Image Hostname ExposedPorts")
	}
	host := obj(m["HostConfig"])
	out["HostConfig"] = pick(host, "NetworkMode Memory NanoCpus CpuQuota CpuPeriod RestartPolicy ReadonlyRootfs")
	out["Mounts"] = rows(m["Mounts"], func(i object) object { return pick(i, "Type Name Destination Driver RW") })
	ns := obj(m["NetworkSettings"])
	out["NetworkSettings"] = object{"Ports": ns["Ports"], "Networks": named(ns["Networks"], "NetworkID EndpointID IPAddress IPPrefixLen Gateway Aliases DNSNames GlobalIPv6Address")}
	return out
}

// Keep credentials, process arguments, bind sources, health output, build
// commands and user-defined labels on the engine side of the socket.
func project(kind string, v any) any {
	m := obj(v)
	switch kind {
	case "/version":
		return pick(m, "Version ApiVersion MinAPIVersion Os Arch KernelVersion Platform")
	case "/info":
		return pick(m, "Name OperatingSystem OSType KernelVersion Architecture ServerVersion NCPU MemTotal Containers ContainersRunning ContainersPaused ContainersStopped Images Driver")
	case "/containers/json":
		return rows(v, containers)
	case "container-json":
		return containers(m)
	case "/images/json":
		return rows(v, func(i object) object {
			return pick(i, "Id ParentId RepoTags RepoDigests Created Size SharedSize Containers")
		})
	case "image-json":
		return pick(m, "Id RepoTags RepoDigests Created Architecture Variant Os Size RootFS")
	case "image-history":
		return rows(v, func(i object) object { return pick(i, "Id Created Size Tags") })
	case "/networks":
		return rows(v, networks)
	case "network":
		return networks(m)
	case "/volumes":
		return object{"Volumes": rows(m["Volumes"], volumes)}
	case "volume":
		return volumes(m)
	}
	return nil
}
