import java.lang.classfile.*;
import java.lang.constant.ClassDesc;
import java.lang.constant.ConstantDescs;
import java.lang.constant.MethodTypeDesc;
import java.nio.file.*;
import java.util.function.Supplier;

public class PatchDialog {
    public static void main(String[] args) throws Exception {
        Path in = Path.of(args[0]);
        Path out = Path.of(args[1]);
        ClassFile cf = ClassFile.of();
        ClassModel model = cf.parse(Files.readAllBytes(in));

        ClassDesc target = ClassDesc.of("versionswap.viabackwards.protocol.v26_3to26_2.Protocol26_3To26_2");
        ClassDesc pkt = ClassDesc.of("versionswap.protocol.protocols.v26_2to26_3.packet.ClientboundPackets26_3");
        ClassDesc pktType = ClassDesc.of("versionswap.protocol.api.protocol.packet.ClientboundPacketType");

        ClassTransform ct = ClassTransform.transformingMethodBodies(
                m -> m.methodName().equalsString("registerPackets"),
                CodeTransform.ofStateful(() -> new CodeTransform() {
                    boolean done = false;
                    @Override
                    public void accept(CodeBuilder builder, CodeElement element) {
                        if (!done) {
                            done = true;
                            builder.aload(0);
                            builder.getstatic(pkt, "SHOW_DIALOG", pkt);
                            builder.invokevirtual(target, "cancelClientbound",
                                    MethodTypeDesc.of(ConstantDescs.CD_void, pktType));
                        }
                        builder.with(element);
                    }
                }));

        byte[] result = cf.transformClass(model, ct);
        Files.write(out, result);
        System.out.println("patched " + in + " -> " + out + " (" + result.length + " bytes)");
    }
}
