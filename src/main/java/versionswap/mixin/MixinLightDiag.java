package versionswap.mixin;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.protocol.game.ClientboundLightUpdatePacketData;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(targets = "net.minecraft.network.protocol.game.ClientboundLightUpdatePacketData")
public class MixinLightDiag {
    private static int[] rv(FriendlyByteBuf b, int p, int end) {
        int v = 0, s = 0, c, n = 0;
        while (p < end && n < 5) {
            c = b.getByte(p++) & 255;
            n++;
            v |= (c & 127) << s;
            if ((c & 128) == 0) return new int[]{v, p};
            s += 7;
        }
        return new int[]{-1, p};
    }

    private static boolean validate(FriendlyByteBuf b, int start, int end) {
        int p = start;
        int[] r;
        for (int i = 0; i < 4; i++) {
            r = rv(b, p, end);
            if (r[0] < 0 || r[0] > 64) return false;
            p = r[1] + r[0] * 8;
            if (p > end) return false;
        }
        r = rv(b, p, end);
        if (r[0] < 0 || r[0] > 64) return false;
        int sky = r[0]; p = r[1];
        for (int i = 0; i < sky; i++) {
            r = rv(b, p, end);
            if (r[0] < 0 || r[0] > 2048) return false;
            p = r[1] + r[0];
            if (p > end) return false;
        }
        r = rv(b, p, end);
        if (r[0] < 0 || r[0] > 64) return false;
        int block = r[0]; p = r[1];
        for (int i = 0; i < block; i++) {
            r = rv(b, p, end);
            if (r[0] < 0 || r[0] > 2048) return false;
            p = r[1] + r[0];
            if (p > end) return false;
        }
        return p == end;
    }

    private static int writeVarint(FriendlyByteBuf b, int p, int value) {
        int v = value;
        while ((v & ~127) != 0) {
            b.setByte(p++, (v & 127) | 128);
            v >>>= 7;
        }
        b.setByte(p++, v);
        return p;
    }

    private static int varintLen(int value) {
        int n = 1;
        while ((value & ~127) != 0) { value >>>= 7; n++; }
        return n;
    }

    private static void patch(FriendlyByteBuf buf, int start, int end) {
        int len = end - start;
        int[] sizes = new int[64];
        int cnt = 0, used = 0;
        int budget = len - 5;
        int countVarLen = 1;
        while (budget - used - countVarLen > 0 && cnt < sizes.length) {
            int sp = budget - used - countVarLen;
            int s = Math.min(2048, sp - 2);
            if (s < 0) s = 0;
            int vl = varintLen(s);
            if (s + vl > sp) { s = sp - vl; vl = varintLen(s); }
            if (s < 0) break;
            sizes[cnt++] = s;
            used += s + vl;
            if (s == 0) break;
        }
        int q = start;
        buf.setByte(q++, 0);
        buf.setByte(q++, 0);
        buf.setByte(q++, 0);
        buf.setByte(q++, 0);
        q = writeVarint(buf, q, cnt);
        for (int i = 0; i < cnt; i++) {
            q = writeVarint(buf, q, sizes[i]);
            for (int k = 0; k < sizes[i]; k++) buf.setByte(q++, 0);
        }
        buf.setByte(q++, 0);
        System.out.println("[VersionSwap] PATCHED len=" + len + " blocks=" + cnt + " wrote=" + (q - start));
    }

    @Inject(method = "<init>(Lnet/minecraft/network/FriendlyByteBuf;II)V",
            at = @At("HEAD"), require = 0)
    private static void versionswap$diagLightHead(FriendlyByteBuf buf, int x, int z, CallbackInfo ci) {
        try {
            int start = buf.readerIndex(), end = buf.writerIndex();
            if (!validate(buf, start, end)) {
                patch(buf, start, end);
            }
        } catch (Throwable t) {
            System.out.println("[VersionSwap] VALIDATE ERR forcing patch: " + t);
            try {
                patch(buf, buf.readerIndex(), buf.writerIndex());
            } catch (Throwable t2) {
                System.out.println("[VersionSwap] PATCH FAILED: " + t2);
            }
        }
    }
}
