package probe;

import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.management.ManagementFactory;
import java.lang.reflect.Method;
import org.apache.dubbo.config.*;
import org.apache.dubbo.config.bootstrap.DubboBootstrap;
import org.springframework.context.annotation.AnnotationConfigApplicationContext;

public class ProxyProbe {
    @Retention(RetentionPolicy.RUNTIME)
    public @interface Marker {}

    public interface InventoryService {
        @Marker
        String queryStock(String sku);
    }

    static String pid() {
        return ManagementFactory.getRuntimeMXBean().getName().split("@")[0];
    }

    public static class Provider implements InventoryService {
        public String queryStock(String sku) {
            return sku + "@" + pid();
        }
    }

    private final InventoryService inventory;

    public ProxyProbe(InventoryService inventory) {
        this.inventory = inventory;
    }

    void verify() throws Exception {
        Method method = InventoryService.class.getMethod("queryStock", String.class);
        Method generated = inventory.getClass().getMethod("queryStock", String.class);
        System.out.println("interface marker " + method.isAnnotationPresent(Marker.class)
            + ", proxy marker " + generated.isAnnotationPresent(Marker.class));
        String reply = (String) method.invoke(inventory, "sku");
        System.out.println("consumer " + pid() + " received " + reply);
        if (!reply.startsWith("sku@") || reply.equals("sku@" + pid())) {
            throw new AssertionError(reply);
        }
        try {
            Provider.class.getMethod("queryStock", String.class).invoke(inventory, "sku");
            throw new AssertionError("Unexpected concrete receiver");
        } catch (IllegalArgumentException expected) {
            System.out.println("Provider method rejected the proxy receiver");
        }
    }

    public static void main(String[] args) throws Exception {
        DubboBootstrap app = DubboBootstrap.getInstance()
            .application(new ApplicationConfig("probe-" + args[0]))
            .registry(new RegistryConfig("N/A"));
        try {
            if ("provider".equals(args[0])) {
                ServiceConfig<InventoryService> service = new ServiceConfig<>();
                service.setInterface(InventoryService.class);
                service.setRef(new Provider());
                app.protocol(new ProtocolConfig("dubbo", 20891)).service(service).start();
                System.out.println("provider ready " + pid());
                app.await();
            } else {
                ReferenceConfig<InventoryService> ref = new ReferenceConfig<>();
                ref.setInterface(InventoryService.class);
                ref.setUrl("dubbo://127.0.0.1:20891");
                app.reference(ref).start();
                try (AnnotationConfigApplicationContext spring = new AnnotationConfigApplicationContext()) {
                    spring.registerBean(InventoryService.class, () -> ref.get());
                    spring.register(ProxyProbe.class);
                    spring.refresh();
                    spring.getBean(ProxyProbe.class).verify();
                }
            }
        } finally {
            app.stop();
        }
    }
}
