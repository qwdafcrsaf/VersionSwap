package versionswap.mixin;

import net.minecraft.core.Holder;
import net.minecraft.core.MappedRegistry;
import net.minecraft.core.RegistrationInfo;
import net.minecraft.resources.ResourceKey;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

import java.util.Optional;

/**
 * 注册表同步兜底：26.3 的部分条目会被协议层映射到 26.1 已存在的同名条目
 * （例如新 biome 回落到 minecraft:badlands），于是同一个 key 被注册两次，
 * 客户端抛 IllegalStateException: Adding duplicate key 直接断线。
 * 这里在注册前检查，已存在就跳过，先到先得。
 */
@Mixin(MappedRegistry.class)
public abstract class MixinMappedRegistry {

    @Inject(method = "register", at = @At("HEAD"), cancellable = true)
    private void versionswap$skipDuplicate(ResourceKey<Object> key, Object value, RegistrationInfo info,
                                           CallbackInfoReturnable<Holder.Reference<Object>> cir) {
        MappedRegistry<Object> self = (MappedRegistry<Object>) (Object) this;
        Optional<Holder.Reference<Object>> existing = self.get(key);
        // 只有「已经绑定过值」的才算真重复；占位 holder（值还空着）必须放行，
        // 否则注册被跳过，freeze 时会报 Unbound values。
        if (existing.isPresent() && existing.get().isBound()) {
            cir.setReturnValue(existing.get());
        }
    }
}
