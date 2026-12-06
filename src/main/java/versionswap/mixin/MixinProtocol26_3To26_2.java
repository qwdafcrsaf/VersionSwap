package versionswap.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import versionswap.protocol.api.protocol.packet.ClientboundPacketType;
import versionswap.protocol.api.protocol.remapper.PacketHandler;
import versionswap.protocol.protocols.v26_2to26_3.packet.ClientboundPackets26_3;

/**
 * 26.3 新增的 SHOW_DIALOG 在 26.1 不存在（26.1 最大包 ID 141，SHOW_DIALOG 是 143）。
 * 它已有默认 handler（passthrough），不能 cancelClientbound（会报 already registered），
 * 必须在 registerPackets 结束后用 replaceClientbound 把 handler 换成 cancel。
 */
@Mixin(targets = "versionswap.backwards.protocol.v26_3to26_2.Protocol26_3To26_2")
public class MixinProtocol26_3To26_2 {

    @Inject(method = "registerPackets", at = @At("TAIL"), require = 0)
    private void versionswap$dropShowDialog(CallbackInfo ci) {
        try {
            java.lang.reflect.Method m = getClass().getMethod("replaceClientbound",
                    ClientboundPacketType.class, PacketHandler.class);
            m.invoke(this, ClientboundPackets26_3.SHOW_DIALOG, (PacketHandler) w -> w.cancel());
        } catch (Throwable ignored) {
        }
    }
}
