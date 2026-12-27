pipeline {
    agent any

    triggers {
        githubPush()          // started by the GitHub webhook
    }

    parameters {
        booleanParam(name: 'RUN_CLEANUP', defaultValue: false, description: 'Remove everything at the end of this build')
        string(name: 'CLEANUP_DELAY_MINUTES', defaultValue: '10', description: 'Waiting time before the cleanup')
        booleanParam(name: 'DEMO_FAILURE', defaultValue: false, description: 'Run one Selenium test that fails on purpose')
    }

    options {
        skipDefaultCheckout()
        disableConcurrentBuilds()
        timeout(time: 3, unit: 'HOURS')
        buildDiscarder(logRotator(numToKeepStr: '15'))
    }

    environment {
        DOCKERHUB        = credentials('dockerhub')            // gives DOCKERHUB_USR and DOCKERHUB_PSW
        DB_PASSWORD      = credentials('shoplite-db-password')
        GRAFANA_PASSWORD = credentials('grafana-password')
        TAG              = "${BUILD_NUMBER}"
        KUBECONFIG       = '/var/lib/jenkins/.kube/config'
        SERVICES         = 'frontend product-service order-service'
    }

    stages {
        stage('1. Code Fetch') {
            steps {
                sh 'rm -rf reports .rendered .home services/*/.venv'
                script {
                    env.GIT_BRANCH = checkout(scm).GIT_BRANCH
                    env.REGISTRY = env.DOCKERHUB_USR     // images are named <Docker Hub user>/shoplite-...
                }
                sh '''
                    mkdir -p reports .home
                    echo "Repository : $(git config --get remote.origin.url)"
                    echo "Branch     : $GIT_BRANCH"
                    echo "Commit     : $(git log -1 --format='%h by %an: %s')"
                    git status --short --branch
                    echo "Checkout completed successfully"
                '''
            }
        }

        stage('2. Code Build') {
            agent { docker { image 'python:3.12-slim-bookworm'; reuseNode true } }
            environment { HOME = "${WORKSPACE}/.home" }
            steps {
                sh '''
                    for service in $SERVICES; do
                        echo "=== Building $service ==="
                        python -m venv "services/$service/.venv"
                        "services/$service/.venv/bin/pip" install --quiet -r "services/$service/requirements-dev.txt"
                        "services/$service/.venv/bin/pip" check
                        "services/$service/.venv/bin/python" -m compileall -q "services/$service"/*.py
                    done
                    echo "All services were built successfully"
                '''
            }
        }

        stage('3. Unit Testing') {
            agent { docker { image 'python:3.12-slim-bookworm'; reuseNode true } }
            environment { HOME = "${WORKSPACE}/.home" }
            steps {
                sh '''
                    result=0
                    for service in $SERVICES; do
                        echo "=== Testing $service ==="
                        (cd "services/$service" && .venv/bin/python -m pytest -v --junitxml="$WORKSPACE/reports/unit-$service.xml") || result=1
                    done
                    exit $result
                '''
            }
            post {
                always { junit testResults: 'reports/unit-*.xml', allowEmptyResults: true }
            }
        }

        stage('4. Docker Images') {
            steps {
                script {
                    for (service in ['frontend', 'product-service', 'order-service']) {
                        def image = docker.build("${env.REGISTRY}/shoplite-${service}:${env.TAG}", "./services/${service}")
                        docker.withRegistry('https://index.docker.io/v1/', 'dockerhub') {
                            image.push()
                            image.push('latest')
                        }
                    }
                }
                sh 'docker images | grep shoplite'
            }
        }

        stage('5. Functional Testing') {
            steps {
                sh '''
                    docker build -t "shoplite-tests:$TAG" functional-tests
                    docker compose -f docker-compose.test.yml up -d --wait --wait-timeout 180
                    docker run --rm --network shoplite-test --shm-size=1g \
                        --user "$(id -u):$(id -g)" \
                        -e BASE_URL=http://frontend:5000 \
                        -e DEMO_FAILURE="$DEMO_FAILURE" \
                        -v "$WORKSPACE/reports:/reports" \
                        "shoplite-tests:$TAG"
                '''
            }
            post {
                always {
                    junit testResults: 'reports/functional.xml', allowEmptyResults: true
                    archiveArtifacts artifacts: 'reports/**', allowEmptyArchive: true
                }
                failure { sh 'docker compose -f docker-compose.test.yml logs --tail=40 || true' }
                cleanup {
                    sh 'docker compose -f docker-compose.test.yml down --volumes || true'
                    sh 'docker rmi "shoplite-tests:$TAG" || true'
                }
            }
        }

        stage('6. Kubernetes Deployment') {
            steps {
                sh '''
                    bash scripts/deploy-app.sh
                    kubectl -n shoplite get deployments,pods,services,pvc,hpa -o wide
                    kubectl get pv
                    echo "Checking the application:"
                    curl --fail --silent --show-error --retry 10 --retry-delay 3 --retry-all-errors http://localhost:30080/health
                    curl --fail --silent --show-error --output /dev/null --retry 5 --retry-delay 3 --retry-all-errors http://localhost:30080/orders
                    echo "The application is reachable on port 30080"
                '''
            }
            post {
                failure { sh 'kubectl -n shoplite get pods; kubectl -n shoplite get events --sort-by=.lastTimestamp | tail -30' }
            }
        }

        stage('7. Prometheus and Grafana') {
            steps {
                sh '''
                    bash scripts/deploy-monitoring.sh
                    kubectl -n monitoring get pods,services
                    curl --fail --silent --show-error --retry 10 --retry-delay 3 --retry-all-errors http://localhost:30090/-/ready
                    curl --fail --silent --show-error --retry 10 --retry-delay 3 --retry-all-errors http://localhost:30030/api/health
                '''
            }
            post {
                failure { sh 'kubectl -n monitoring get pods; kubectl -n monitoring get events --sort-by=.lastTimestamp | tail -30' }
            }
        }

        stage('8. Cleanup') {
            when { expression { params.RUN_CLEANUP } }
            steps {
                echo "Cleanup starts in ${params.CLEANUP_DELAY_MINUTES} minutes"
                sleep time: params.CLEANUP_DELAY_MINUTES.toInteger(), unit: 'MINUTES'
                sh 'bash scripts/cleanup.sh'
            }
        }
    }

    post {
        success { echo "Pipeline finished: version ${env.TAG}" }
        failure { echo 'Pipeline failed: the stages after the failed one were skipped' }
    }
}
