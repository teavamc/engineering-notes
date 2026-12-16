# A Spring-injected Dubbo proxy in two JVMs

I used JDK 8, Dubbo 3.3.6, Spring Context 5.3.31, Netty 4.1.101.Final, Hessian Lite 4.0.4, Javassist 3.30.2-GA, Fastjson2 2.0.56 and SLF4J API 1.7.36. The example uses a direct URL with no registry. Run on an isolated development machine with port 20891 free. Stop the provider after the experiment.

With those dependencies on the classpath, run these commands from this directory on Linux. Use the same classpath in a second terminal for the consumer.

```sh
mkdir -p classes
javac -cp "$CP" -d classes ProxyProbe.java
java -cp "classes:$CP" probe.ProxyProbe provider
```

```sh
java -cp "classes:$CP" probe.ProxyProbe consumer
```

The returned suffix should match the provider's printed PID and differ from the consumer's. The concrete method must reject the proxy receiver. Compare the marker on the two declarations. A different proxy generator may give a different marker result.

This isolates the reflective call and direct annotation lookup. The marker is a stand-in. No LocalMCP scanner, Spring AI callback, model, MCP server or production service participates.
