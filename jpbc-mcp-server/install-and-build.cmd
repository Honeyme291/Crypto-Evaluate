@echo off
setlocal

echo === Installing local JPBC jars to Maven local repo ===

call mvn install:install-file -Dfile=jars/jpbc-api-2.0.0.jar -DgroupId=it.unisa.dia.gas -DartifactId=jpbc-api -Dversion=2.0.0 -Dpackaging=jar -q
call mvn install:install-file -Dfile=jars/jpbc-plaf-2.0.0.jar -DgroupId=it.unisa.dia.gas -DartifactId=jpbc-plaf -Dversion=2.0.0 -Dpackaging=jar -q
call mvn install:install-file -Dfile=jars/jpbc-pbc-2.0.0.jar -DgroupId=it.unisa.dia.gas -DartifactId=jpbc-pbc -Dversion=2.0.0 -Dpackaging=jar -q
call mvn install:install-file -Dfile=jars/jpbc-crypto-2.0.0.jar -DgroupId=it.unisa.dia.gas -DartifactId=jpbc-crypto -Dversion=2.0.0 -Dpackaging=jar -q
call mvn install:install-file -Dfile=jars/jpbc-mm-2.0.0.jar -DgroupId=it.unisa.dia.gas -DartifactId=jpbc-mm -Dversion=2.0.0 -Dpackaging=jar -q
call mvn install:install-file -Dfile=jars/bcprov-jdk16-1.46.jar -DgroupId=org.bouncycastle -DartifactId=bcprov-jdk16 -Dversion=1.46 -Dpackaging=jar -q
call mvn install:install-file -Dfile=jars/jna-3.2.5.jar -DgroupId=net.java.dev.jna -DartifactId=jna -Dversion=3.2.5 -Dpackaging=jar -q
call mvn install:install-file -Dfile=jars/commons-codec-1.17.1.jar -DgroupId=commons-codec -DartifactId=commons-codec -Dversion=1.17.1 -Dpackaging=jar -q

echo === Building MCP Server ===
call mvn package -DskipTests -B

echo === Done ===
echo Run with: java -jar target\mcp-server.jar
