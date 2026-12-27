# Kali vera dentro Debian: docker run --rm --privileged -v $PWD:/w:ro --tmpfs /var/lib/containers:size=3g IMMAGINE bash /w/prove/prova-kali.sh
# (IMMAGINE: debian:trixie-slim con podman crun catatonit sudo zsh ca-certificates python3 util-linux expect)
exec 2>&1
useradd -m -u 1000 -s /bin/zsh ada; echo 'ada ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/a; mkdir -p /run/user/1000 /media; chown ada /run/user/1000; mkdir -p /etc/containers
printf '[containers]\ncgroups="disabled"\n[engine]\ncgroup_manager="cgroupfs"\n' > /etc/containers/containers.conf; mount --make-rshared /
R=/w/config/includes.chroot; cp $R/usr/local/bin/kali $R/usr/local/bin/deft /usr/local/bin/; mkdir -p /usr/share/orbita/terminale; cp $R/usr/share/orbita/kali.tsv /usr/share/orbita/; cp $R/usr/share/orbita/terminale/orbita.zsh /usr/share/orbita/terminale/
echo 'source /usr/share/orbita/terminale/orbita.zsh' > /home/ada/.zshrc; mkdir /home/ada/lavoro; chown -R ada: /home/ada
expect -c 'set timeout 100; spawn su ada -s /bin/zsh -c "cd; kali true"; expect "preparo?"; send "\r"; expect eof' | tail -1
cat > /home/ada/x.exp <<'X'
set timeout 70; set env(NO_COLOR) 1; spawn zsh -i; sleep 1
proc c {t n} {
  send "$t; echo FINE$n=\$?\r"
  expect {
    -re "FINE$n=\[0-9\]+" {}
    "continue" { send "y\r"; exp_continue }
    timeout { puts "TEMPO $t" }
  }
}
c "hashid 5f4dcc3b5aa765d61d8327deb882cf99" 1
c "sudo netdiscover -h" 2
c "sudo id -un" 3
c "foremost -V" 4
c "nonesiste" 5
send "exit\r"; expect eof
X
su - ada -c 'cd ~/lavoro; timeout 130 expect ~/x.exp' | tr -d '\r' | sed 's/\x1b\[[0-9;?]*[a-zA-Z]//g' | grep -aE 'MD5|MD2|etdiscover [0-9]|Usage|^root|^FINE|^1\.5|not found|TEMPO|strumento di Kali|Non install'
