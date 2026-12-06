import java.lang.classfile.*;
import java.lang.classfile.instruction.*;
import java.lang.constant.*;
import java.nio.file.*;

/**
 * 给 Protocol26_3To26_2.registerPackets() 插入 CONFIG 阶段的包 ID 映射。
 * 26.3 在 CONFIG 阶段新增 POST_EFFECTS(id=10)，导致 11..20 全部后移一位，
 * 这里显式补上 src -> src-1 的映射，避免后续包被误解析。
 */
public class PatchConfigIds {

    static final ClassDesc STATE = ClassDesc.of("versionswap.protocol.api.protocol.packet.State");
    static final ClassDesc HANDLER = ClassDesc.of("versionswap.protocol.api.protocol.remapper.PacketHandler");
    static final ClassDesc TARGET = ClassDesc.of("versionswap.viabackwards.protocol.v26_3to26_2.Protocol26_3To26_2");
    static final ClassDesc VOID = ConstantDescs.CD_void;
    static final ClassDesc INT = ConstantDescs.CD_int;
    static final ClassDesc BOOL = ConstantDescs.CD_boolean;

    public static void main(String[] args) throws Exception {
        Path in = Path.of(args[0]);
        Path out = Path.of(args[1]);
        byte[] bytes = Files.readAllBytes(in);
        ClassFile cf = ClassFile.of();
        ClassModel cm = cf.parse(bytes);

        MethodTypeDesc mt = MethodTypeDesc.of(VOID, STATE, INT, INT, HANDLER, BOOL);

        byte[] result = cf.transformClass(cm, ClassTransform.transformingMethodBodies(
                mm -> mm.methodName().equalsString("registerPackets"),
                CodeTransform.ofStateful(() -> new CodeTransform() {
                    boolean done = false;

                    @Override
                    public void accept(CodeBuilder b, CodeElement e) {
                        if (!done) {
                            done = true;
                            // CONFIG 阶段：src 11..20 -> dst 10..19（26.3 新增 POST_EFFECTS 导致后移一位）
                            for (int src = 11; src <= 20; src++) {
                                b.aload(0);
                                b.getstatic(STATE, "CONFIGURATION", STATE);
                                b.bipush(src);
                                b.bipush(src - 1);
                                b.aconst_null();
                                b.iconst_1();
                                b.invokevirtual(TARGET, "registerClientbound", mt);
                            }
                        }
                        b.with(e);
                    }
                })));

        Files.write(out, result);
        System.out.println("patched " + in.getFileName() + " -> " + out.getFileName()
                + " (" + bytes.length + " -> " + result.length + " bytes)");
    }
}
